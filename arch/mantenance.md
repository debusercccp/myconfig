# Guida all'Ottimizzazione e Manutenzione di Arch Linux

Questo documento raccoglie le configurazioni e i comandi essenziali per mantenere il sistema stabile, veloce e al riparo da aggiornamenti problematici tramite l'uso integrato di Snapper, GRUB, Reflector, Informant e la gestione dei file `.pacnew`.

---

## 1. Btrfs e Snapper (Gestione Snapshot)
Lo stack `snapper` + `snap-pac` garantisce la creazione di snapshot automatici prima e dopo ogni operazione di `pacman` e la manutenzione temporale del sistema. Il filesystem è strutturato con un subvolume dedicato `@snapshots` montato in `/.snapshots`.

Config, timer "ogni 3 giorni" e installazione: vedi [`snapper/README.md`](snapper/README.md).

### Comandi utili
* **Vedere tutti gli snapshot disponibili:**
```bash
  snapper -c root list

```

* **Creare uno snapshot manuale protetto (es. prima di modifiche critiche):**
```bash
sudo snapper -c root create --description "Descrizione" --cleanup-algorithm ""

```


* **Vedere cosa è cambiato tra due snapshot (es. tra pre e post aggiornamento):**
```bash
snapper -c root status ID_PRE..ID_POST

```


* **Vedere il diff esatto del testo dei file modificati:**
```bash
sudo snapper -c root diff ID_PRE..ID_POST /etc/

```



---

## 2. Integrazione GRUB e Rollback di Emergenza

Per poter avviare il sistema direttamente da uno snapshot precedente in caso di kernel panic o sistema non avviabile, utilizziamo `grub-btrfs`.

### Installazione e configurazione iniziale (tramite AUR)

L'installazione include il demone `inotify-tools` per aggiornare automaticamente il menu all'avvio:

```bash
# Installazione da AUR con yay
yay -S grub-btrfs inotify-tools

# Abilitazione del demone per aggiornare GRUB in tempo reale
sudo systemctl enable --now grub-btrfsd

# Generazione iniziale del menu di GRUB
sudo grub-mkconfig -o /boot/grub/grub.cfg

```

### Procedura di Rollback (Se il sistema si rompe)

1. Al riavvio del computer, nel menu di GRUB seleziona **Arch Linux snapshots**.
2. Scegli uno snapshot funzionante (es. l'ultimo snapshot "pre" pacman) e avvialo. Il sistema si avvierà in *sola lettura*.
3. Per rendere il ripristino definitivo, monta la radice del disco e clona lo snapshot sopra il subvolume principale `@`:
```bash
# Monta il top-level Btrfs
sudo mkdir -p /mnt/btrfs-root
sudo mount -o subvolid=5 /dev/nvme0n1p2 /mnt/btrfs-root

# Archivia il sistema rotto
sudo mv /mnt/btrfs-root/@ /mnt/btrfs-root/@_bad

# Clona lo snapshot (sostituisci N con l'ID dello snapshot in uso)
sudo btrfs subvolume snapshot /mnt/btrfs-root/@snapshots/N/snapshot /mnt/btrfs-root/@

# Smonta e riavvia
sudo umount /mnt/btrfs-root
sudo rmdir /mnt/btrfs-root
sudo reboot

```

## Come Eseguire un Rollback del Sistema (Ripristino da Snapshot)

Se un aggiornamento rompe il sistema (es. kernel panic, black screen o rimozione accidentale di pacchetti critici), la procedura più sicura su Arch Linux per tornare indietro è la **sostituzione manuale del subvolume radice (`@`)**.

> **Nota bene:** Non usare il comando `snapper rollback` nativo, poiché entra in conflitto con il layout standard dei subvolumi di Arch Linux.

### Procedura Passo-Passo

Se il sistema non si avvia, usa il menu di GRUB ("Arch Linux snapshots") per avviare uno snapshot funzionante in sola lettura, poi apri un terminale e segui questi passaggi. Se il sistema si avvia ancora, puoi eseguirli direttamente.

**1. Montare la vera radice del disco (Top-Level 5)**
Il disco NVMe (o SSD) deve essere montato integralmente per poter gestire i subvolumi.
```bash
sudo mkdir -p /mnt/btrfs-root
# Assicurati di usare il device corretto (es. /dev/nvme0n1p2 o /dev/sda2)
sudo mount -o subvolid=5 /dev/nvme0n1p2 /mnt/btrfs-root

```

**2. Archiviare il sistema rotto/corrente**
Invece di cancellare il sistema attuale, rinominalo in `@_bad`. In questo modo, se dovessi recuperare dei file personali recenti, potrai ancora accedervi in seguito.

```bash
sudo mv /mnt/btrfs-root/@ /mnt/btrfs-root/@_bad

```

**3. Clonare lo snapshot funzionante**
Sostituisci `NUMERO_ID` con l'ID dello snapshot a cui vuoi tornare (es. `83` o l'ultimo numero noto prima del disastro).

```bash
sudo btrfs subvolume snapshot /mnt/btrfs-root/@snapshots/NUMERO_ID/snapshot /mnt/btrfs-root/@

```

**4. Smontare e riavviare**
Ora il nuovo `@` è pronto. Pulisci e riavvia la macchina:

```bash
sudo umount /mnt/btrfs-root
sudo rmdir /mnt/btrfs-root
sudo reboot

```

### Manutenzione Post-Rollback

Dopo il riavvio, verifica che il sistema funzioni perfettamente.
Per recuperare spazio su disco (visto che `@_bad` conterrà tutti i file della versione danneggiata), ricordati di eliminarlo definitivamente con:

```bash
sudo btrfs subvolume delete /@_bad

```

---

### Extra: Ripristinare un singolo file senza riavvio

Se hai solo modificato un file per sbaglio (es. in `/etc/`) e non vuoi fare il rollback di tutto il sistema, puoi copiare il file direttamente dallo snapshot corrispondente:

```bash
# Esempio: recuperare pacman.conf dallo snapshot 83
sudo cp /.snapshots/83/snapshot/etc/pacman.conf /etc/pacman.conf

```

```

```


---

## 3. Reflector (Ottimizzazione Mirror)

Reflector interroga l'API di Arch Linux per trovare i mirror più veloci e aggiornati, ignorando quelli andati offline o con latenze elevate.

### Generazione della Mirrorlist

* **Lista mista bilanciata (Italia prioritaria, Germania come fallback):**
```bash
# 1. Server IT in testa
sudo reflector --country Italy --protocol https --sort rate --save /etc/pacman.d/mirrorlist
# 2. Server DE in coda
sudo reflector --country Germany --latest 5 --protocol https --sort rate | sudo tee -a /etc/pacman.d/mirrorlist

```


* **Verificare la provenienza dei server correnti:**
```bash
grep '^Server' /etc/pacman.d/mirrorlist

```



---

## 4. Informant (Sicurezza Aggiornamenti)

Informant impedisce a `pacman` di completare transazioni se ci sono comunicazioni critiche (Breaking Changes) non lette sul sito di Arch Linux.

### Comandi utili

* **Controllare se ci sono news non lette:**
```bash
informant check

```


* **Leggere le news (e sbloccare pacman):**
```bash
informant read

```


* **Resettare lo stato (segna come non lette, utile per testare l'hook):**
```bash
informant reset

```



---

## 5. Gestione file `.pacnew` e Hook Pacman

Quando un aggiornamento di sistema modifica un file di configurazione in `/etc/` che era stato precedentemente alterato, pacman salva la nuova versione con estensione `.pacnew` per non sovrascrivere il setup locale.

### Comandi utili

* **Cercare file .pacnew o .pacsave orfani:**
```bash
pacdiff -o

```


* **Risolvere i conflitti interattivamente con Neovim:**
```bash
sudo DIFFPROG="nvim -d" pacdiff

```


*(Opzioni durante il merge: `[V]`iew, `[M]`erge, `[S]`kip, `[R]`emove pacnew, `[O]`verwrite).*

### Automazione tramite Hook di Pacman

Avviso colorato automatico a fine transazione pacman in caso di conflitti da risolvere. Configurato in `/etc/pacman.d/hooks/99-pacnew-warn.hook`:

```ini
[Trigger]
Operation = Install
Operation = Upgrade
Operation = Remove
Type = Package
Target = *

[Action]
Description = Controllo presenza file .pacnew o .pacsave...
When = PostTransaction
Exec = /usr/bin/bash -c "out=$(pacdiff -o 2>/dev/null); if [ -n \"$out\" ]; then echo -e '\n\e[1;31m==> ATTENZIONE: Trovati file .pacnew o .pacsave non gestiti!\e[0m'; echo \"$out\"; echo -e '\e[1;33mEsegui: sudo DIFFPROG=\"nvim -d\" pacdiff\e[0m\n'; fi"

```

Copia: [`etc/pacman.d/hooks/99-pacnew-warn.hook`](etc/pacman.d/hooks/99-pacnew-warn.hook).

> **Nota (corretto il 26/11/2026):** `pacdiff -o` esce con codice 0 anche quando non trova niente. La versione precedente controllava il codice di uscita e quindi mostrava l'avviso a **ogni** transazione. Ora si controlla che l'output non sia vuoto.



---

## 6. Spegnimento durante `pacman -Syu` / sistema che non si avvia

Successo il 26/11/2026: il portatile si è spento durante gli hook post-transazione (mentre DKMS compilava nvidia). I pacchetti erano già tutti installati, ma l'hook `60-mkinitcpio-remove` aveva già tolto il kernel vecchio da `/boot`, mentre `90-mkinitcpio-install`, che copia quello nuovo, non è mai partito. Risultato: GRUB mostrava solo "UEFI Firmware Settings" e "Arch Linux snapshots".

> **Attenzione:** in questo caso la voce **"Arch Linux snapshots" non serve**. Gli snapshot contengono `/`, ma il kernel e l'initramfs stanno sulla ESP (`/boot`, vfat), che non viene salvata negli snapshot. Serve la **live USB**: tienine sempre una pronta.

### Come funziona un aggiornamento (per capire dove si è rotto)

1. `05-snap-pac-pre`: snapshot "pre"
2. `60-mkinitcpio-remove` e `71-dkms-remove`: rimuovono kernel e moduli vecchi
3. `transaction started` → estrazione dei file → `transaction completed`
4. hook post-transazione in ordine: depmod, **`70-dkms-install`** (lento), **`90-mkinitcpio-install`** (kernel e initramfs in /boot), icone, schemi, desktop database…
5. `zz-snap-pac-post`: snapshot "post"

Le ultime righe di `/var/log/pacman.log` dicono in quale fase si è fermato:
- **Manca `transaction completed`:** i file dei pacchetti possono essere a metà → vanno reinstallati tutti.
- **C'è `transaction completed`:** i file sono a posto, mancano solo gli hook successivi → basta rieseguirli (reinstallando).

### A. Ripristino dalla live USB

```bash
# 1. monta la root e fai il chroot (le altre partizioni le monta "mount -a" da fstab)
mount -o subvol=@ /dev/nvme0n1p2 /mnt
arch-chroot /mnt
mount -a

# 2. PRIMA di lanciare pacman: guarda com'è finita l'ultima transazione
#    e salva la lista dei pacchetti (un nuovo pacman la renderebbe "non più l'ultima")
tail -30 /var/log/pacman.log
PKGS=$(sed -n "$(grep -n 'transaction started' /var/log/pacman.log | tail -1 | cut -d: -f1),\$p" \
       /var/log/pacman.log | grep -oP '\[ALPM\] (upgraded|installed|reinstalled|downgraded) \K\S+' | sort -u)
echo $PKGS

# 3. sblocca pacman (solo se non c'è nessun pacman in esecuzione, e in chroot non c'è)
rm -f /var/lib/pacman/db.lck

# 4. completa l'aggiornamento e reinstalla i pacchetti di quella transazione:
#    così rigirano TUTTI gli hook (dkms, mkinitcpio, cache varie)
pacman -Syu
pacman -S $PKGS

# 5. se tra i pacchetti c'era grub (il binario sulla ESP non si aggiorna da solo)
grub-install --target=x86_64-efi --efi-directory=/boot --removable
grub-mkconfig -o /boot/grub/grub.cfg

# 6. controlla che il kernel ci sia ed esci
ls -l /boot          # devono esserci vmlinuz-linux e initramfs-linux.img
exit
umount -R /mnt
reboot
```

### B. Diagnostica dopo il riavvio

Lo script `diag-boot.sh` (in questa cartella) è in **sola lettura** e raccoglie tutto in un file:

```bash
sudo bash ~/dotfiles/myconfig/arch/diag-boot.sh
# → /var/tmp/diag-boot-AAAAMMGG-HHMM.txt
```

Cosa guardare, sezione per sezione:

| Sezione | È a posto se… | Se non lo è |
|---|---|---|
| 1. Ultima transazione | `COMPLETATA` e nella lista degli hook c'è `zz-snap-pac-post.hook` | reinstalla i pacchetti della transazione (punto A.4, anche senza chroot) |
| 1b. Versioni | tutte `OK` | `sudo pacman -S <pacchetto>` |
| 2. Integrità | nessun file mancante/alterato, nessun file da 0 byte recente | reinstalla il pacchetto proprietario |
| 3. Kernel | `uname -r` = `pacman -Q linux`, `dkms status` = installed, vermagic nvidia = kernel attuale | `sudo dkms autoinstall` oppure reinstalla `nvidia-open-dkms`, poi `sudo mkinitcpio -P` |
| 4. ESP / bootloader | nessun avviso `FAT-fs`, versione di `bootctl` (Product) = pacchetto grub | vedi sotto: fsck dell'ESP / `grub-install` |
| 5. GRUB | solo "Arch Linux", "Advanced options", "UEFI Firmware Settings", "Arch Linux snapshots" | controlla gli script eseguibili in `/etc/grub.d` e `GRUB_DISABLE_BOOTNEXT` |
| 6. Btrfs | tutti i contatori a 0 | scrub (sotto); se gli errori persistono, controlla il disco con `smartctl` |
| 7. Log | nessuna unità fallita; l'ultima riga del boot precedente indica l'ora dello spegnimento | |
| 8. Pacnew | nessun file nato dall'aggiornamento | `sudo DIFFPROG="nvim -d" pacdiff` |
| 9. Snapper | nessun "pre" senza "post", a parte quelli noti | solo estetico: `sudo snapper -c root modify -d "descrizione" N` |

### C. Controlli dopo uno spegnimento brusco

```bash
# ESP (vfat): serve dosfstools; -n = sola lettura, poi -a solo se trova errori
sudo umount /boot && sudo fsck.vfat -n /dev/nvme0n1p1; sudo mount /boot

# Btrfs: scrub in primo piano (~2 minuti per 260 GiB)
sudo btrfs scrub start -B -d /
```

I messaggi `system.journal corrupted or uncleanly shut down` al boot successivo sono normali: journald sostituisce i file da solo.

### Scelte di configurazione da non annullare (fatte il 26/11/2026)

- **GRUB è installato `--removable`**: c'è solo `/boot/EFI/BOOT/BOOTX64.EFI` e in NVRAM non c'è nessuna voce GRUB. Dopo ogni aggiornamento del pacchetto `grub` va rilanciato `grub-install` (punto A.5), altrimenti il binario sulla ESP resta alla versione vecchia.
- **Voci "EFI BootNext" disattivate** con `GRUB_DISABLE_BOOTNEXT=true` in `/etc/default/grub`. Non usare `NoUpgrade` per `31_efi_bootnext`: pacman creerebbe un `.pacnew` eseguibile e `grub-mkconfig` eseguirebbe anche quello (non scarta i `.pacnew`).
- **Niente UKI**: `default_uki` e `fallback_uki` sono commentati in `/etc/mkinitcpio.d/linux.preset` e `/etc/grub.d/15_uki` non è eseguibile.
- **`cpu-epp.service`** ha `WantedBy=graphical.target`: con `multi-user.target` formava un ciclo d'ordinamento con power-profiles-daemon e non partiva mai.

### Prevenzione

- Aggiorna con l'**alimentatore collegato**: la compilazione DKMS di nvidia è lunga e assorbe molta energia.
- Tieni una **live USB** Arch aggiornata.
