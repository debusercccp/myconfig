#!/bin/bash
# diag-boot.sh: diagnostica in SOLA LETTURA dopo un aggiornamento interrotto,
# uno spegnimento brusco o problemi di avvio. Non modifica nulla.
#
# Uso:   sudo bash diag-boot.sh [file_output]
# Default output: /var/tmp/diag-boot-AAAAMMGG-HHMM.txt (leggibile dall'utente)
# Vedi mantenance.md, sezione 6, per come leggere il risultato.

if [ "$EUID" -ne 0 ]; then
    echo "Serve root: sudo bash $0 [file_output]" >&2
    exit 1
fi

OUT="${1:-/var/tmp/diag-boot-$(date +%Y%m%d-%H%M).txt}"
export LC_ALL=C          # output in inglese, così i filtri funzionano
LOG=/var/log/pacman.log
exec 3>&1 >"$OUT" 2>&1
s(){ echo; echo "=================== $* ==================="; }

# ---------------------------------------------------------------- pacman
s "1. ULTIMA TRANSAZIONE PACMAN"
last_start=$(grep -n '\[ALPM\] transaction started' "$LOG" | tail -1 | cut -d: -f1)
cmd_line=$(head -n "$last_start" "$LOG" | grep -n '\[PACMAN\] Running' | tail -1 | cut -d: -f1)
total=$(wc -l < "$LOG")
tx_ts=$(sed -n "${last_start}p" "$LOG" | grep -oP '^\[\K[0-9T:-]+' | tr T ' ')
echo "Inizio transazione: $tx_ts"
if sed -n "${last_start},\$p" "$LOG" | grep -q '\[ALPM\] transaction completed'; then
    echo "Stato: COMPLETATA (file estratti). Controlla sotto se gli hook sono finiti."
else
    echo "Stato: *** MAI COMPLETATA *** (interrotta durante l'estrazione dei file)"
fi
echo "--- ultime righe registrate (dove si è fermato) ---"
tail -5 "$LOG"
echo "--- hook eseguiti dopo la transazione ---"
sed -n "${last_start},\$p" "$LOG" | grep -oP "running '\K[^']+" | tr '\n' ' '; echo
echo "--- log completo dal comando pacman (max 300 righe) ---"
sed -n "${cmd_line},\$p" "$LOG" | head -300
[ $((total - cmd_line)) -gt 300 ] && echo "[... troncato, vedi $LOG]"

s "1b. PACCHETTI DELLA TRANSAZIONE: versione attesa vs installata"
sed -n "${last_start},\$p" "$LOG" | grep -oP '\[ALPM\] (upgraded|installed|reinstalled|downgraded) \K.*' |
while read -r name rest; do
    want=$(echo "$rest" | tr -d '()' | awk '{print $NF}')   # "(a -> b)" o "(b)" -> b
    have=$(pacman -Q "$name" 2>/dev/null | awk '{print $2}')
    flag=OK; [ "$want" != "$have" ] && flag="*** DIVERSA ***"
    printf '%-30s atteso %-25s installato %-25s %s\n' "$name" "$want" "${have:-ASSENTE}" "$flag"
done
TXPKGS=$(sed -n "${last_start},\$p" "$LOG" | grep -oP '\[ALPM\] (upgraded|installed|reinstalled|downgraded) \K\S+' | sort -u)

# ---------------------------------------------------------------- integrità
s "2. FILE MANCANTI (pacman -Qk, tutti i pacchetti)"
pacman -Qk 2>&1 | grep -v ' 0 missing files' || echo "nessun file mancante"

s "2b. FILE ALTERATI nei pacchetti della transazione (pacman -Qkk)"
[ -n "$TXPKGS" ] && pacman -Qkk $TXPKGS 2>&1 | grep -v ' 0 altered files' || true

s "2c. FILE DA 0 BYTE modificati dopo l'inizio della transazione"
[ -n "$tx_ts" ] && find /usr /etc /boot -xdev -type f -size 0 -newermt "$tx_ts" 2>/dev/null |
    while read -r f; do echo "$(pacman -Qoq "$f" 2>/dev/null || echo '(nessun pacchetto)')  $f"; done

# ---------------------------------------------------------------- kernel
s "3. KERNEL / INITRAMFS / DKMS"
echo "in esecuzione: $(uname -r)"; pacman -Q linux linux-headers 2>&1
echo "moduli presenti:"; ls /usr/lib/modules/
ls -l /boot
dkms status 2>&1
echo "vermagic nvidia: $(modinfo -F vermagic nvidia 2>&1)"
lsmod | grep -E '^nvidia' ; nvidia-smi --query-gpu=name,driver_version,pstate --format=csv 2>&1

# ---------------------------------------------------------------- boot
s "4. ESP / UKI / BOOTLOADER"
ls -laR /boot/EFI 2>&1 | head -40
grep -vE '^\s*(#|$)' /etc/mkinitcpio.d/*.preset
for f in /boot/EFI/Linux/*.efi; do
    [ -e "$f" ] || continue
    echo "--- UKI $f"; ukify inspect "$f" 2>&1 | grep -A4 -E '^\.(uname|cmdline):'
done
echo "--- bootloader in uso / pacchetto grub"
bootctl status --no-pager 2>&1 | grep -E 'Product|Secure Boot'
pacman -Q grub
echo "--- efibootmgr"; efibootmgr 2>&1 | head -30
echo "--- ESP: avvisi al boot"; journalctl -b -k --no-pager | grep -i 'FAT-fs' || echo "nessun avviso FAT"

s "5. VOCI DI GRUB (grub.cfg)"
ls -l /boot/grub/grub.cfg
grep -n -E '^### BEGIN|^\s*(menuentry|submenu|uki)\b' /boot/grub/grub.cfg |
    sed -E "s/(menuentry|submenu) ('[^']*'|\"[^\"]*\").*/\1 \2/"
echo "--- script eseguibili in /etc/grub.d"
ls -l /etc/grub.d/ | grep -E '^-..x|^l'
grep -E 'GRUB_DISABLE_BOOTNEXT' /etc/default/grub || echo "GRUB_DISABLE_BOOTNEXT non impostato"

# ---------------------------------------------------------------- filesystem
s "6. BTRFS"
btrfs device stats /
btrfs scrub status /
journalctl -b -k --no-pager | grep -iE 'btrfs (error|warning|critical)' || echo "nessun errore btrfs nel boot attuale"

# ---------------------------------------------------------------- log
s "7. SERVIZI E LOG"
systemctl --failed --no-pager
journalctl --list-boots --no-pager | tail -4
echo "--- boot attuale, warning (filtrati)"
journalctl -b -p warning --no-pager -o short |
    grep -vE 'dbus-broker-launch|mod.rt: RTKit|nvAssertOkFailedNoLog|sudo\[' | tail -80
echo "--- boot precedente: errori"
journalctl -b -1 -p err --no-pager -o short 2>&1 | tail -40
echo "--- boot precedente: ultime 25 righe (ora dello spegnimento)"
journalctl -b -1 --no-pager -o short-precise 2>&1 | tail -25

# ---------------------------------------------------------------- config
s "8. PACNEW / PACSAVE"
find /etc /boot -xdev \( -name '*.pacnew' -o -name '*.pacsave' \) \
    -printf '%TY-%Tm-%Td %TH:%TM  %p\n' 2>/dev/null | sort || true

s "9. SNAPPER"
snapper -c root list 2>&1 | tail -10
echo "--- snapshot 'pre' senza 'post' (aggiornamenti interrotti)"
snapper --csvout -c root list --columns number,type,pre-number,description 2>/dev/null |
awk -F, 'NR>1 && $2=="pre"{pre[$1]=$0} NR>1 && $2=="post"{delete pre[$3]} END{for(k in pre) print pre[k]}'

s "FINE"
exec >&3
[ -n "$SUDO_USER" ] && chown "$SUDO_USER": "$OUT"
echo "Diagnostica salvata in: $OUT"
