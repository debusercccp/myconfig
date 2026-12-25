# Combinazioni di tasti di Neovim

`<leader>` = `Spazio` · `C-x` = `Ctrl+x` · `S-` = `Shift` · `M-` = `Alt`

Modalità: **n** normale, **i** inserimento, **v** visuale, **t** terminale.

## Definite in `init.lua`

| Tasto | Mod. | Azione |
|---|---|---|
| `<leader>e` | n | Apre/chiude l'albero dei file |
| `<leader>ff` | n | Cerca file per nome |
| `<leader>fg` | n | Cerca testo nei file |
| `<leader>cc` | n, v | Menu AI (Gen) |
| `C-\` | n, i, t | Apre/chiude il terminale in basso |
| `gd` | n | Va alla definizione (con LSP) |
| `K` | n | Mostra la documentazione (con LSP) |
| `<leader>rn` | n | Rinomina il simbolo (con LSP) |

## Albero dei file (nvim-tree)

Valgono solo con il cursore nell'albero.

### Creare e modificare

| Tasto | Azione |
|---|---|
| `a` | Crea un file (con `/` finale crea una cartella) |
| `r` | Rinomina |
| `e` | Rinomina senza toccare l'estensione |
| `C-r` | Rinomina partendo dal nome vuoto |
| `u` | Rinomina il percorso completo |
| `gp` | Sposta |
| `d` / `Canc` | Elimina definitivamente |
| `D` | Sposta nel cestino |
| `x` / `c` / `p` | Taglia / copia / incolla |
| `y` | Copia il nome |
| `ge` | Copia il nome senza estensione |
| `Y` / `gy` | Copia il percorso relativo / assoluto |

### Aprire

| Tasto | Azione |
|---|---|
| `Invio` / `o` / doppio clic | Apre |
| `O` | Apre senza scegliere la finestra |
| `Tab` | Anteprima |
| `C-v` / `C-x` | Apre in split verticale / orizzontale |
| `C-t` | Apre in una nuova scheda |
| `C-e` | Apre al posto dell'albero |
| `s` | Apre con il programma di sistema |
| `.` | Esegue un comando sul file |

### Muoversi

| Tasto | Azione |
|---|---|
| `P` | Va alla cartella superiore |
| `Backspace` | Chiude la cartella |
| `<` / `>` | Elemento precedente / successivo allo stesso livello |
| `K` / `J` | Primo / ultimo elemento dello stesso livello |
| `-` | Porta la radice alla cartella superiore |
| `C-]` / doppio clic destro | Usa la cartella come radice |
| `E` / `W` | Espande / comprime tutto |
| `[c` / `]c` | Modifica git precedente / successiva |
| `[e` / `]e` | Diagnostica precedente / successiva |
| `S` | Cerca un elemento |

### Filtri, segnalibri e altro

| Tasto | Azione |
|---|---|
| `f` / `F` | Avvia / cancella il filtro dal vivo |
| `H` | Mostra/nasconde i dotfile |
| `I` | Mostra/nasconde i file ignorati da git |
| `C` | Filtra i file senza modifiche git |
| `B` | Filtra i file non aperti in un buffer |
| `M` | Filtra i file senza segnalibro |
| `U` | Attiva/disattiva il filtro personalizzato |
| `L` | Raggruppa/separa le cartelle vuote annidate |
| `m` | Mette/toglie il segnalibro |
| `bd` / `bt` / `bmv` | Elimina / cestina / sposta i file con segnalibro |
| `C-k` | Informazioni sul file |
| `R` | Aggiorna |
| `g?` | Aiuto |
| `q` | Chiude l'albero |

## Finestra di ricerca (Telescope)

| Tasto | Mod. | Azione |
|---|---|---|
| `C-n` / `C-p` | i | Risultato successivo / precedente |
| `↓` / `↑` | i, n | Risultato successivo / precedente |
| `j` / `k` | n | Risultato successivo / precedente |
| `gg` / `G` | n | Primo / ultimo risultato |
| `H` / `M` / `L` | n | In alto / al centro / in basso |
| `Invio` | i, n | Apre |
| `C-x` / `C-v` / `C-t` | i, n | Apre in split orizzontale / verticale / nuova scheda |
| `C-u` / `C-d` | i, n | Scorre l'anteprima su / giù |
| `PagSu` / `PagGiù` | i, n | Scorre i risultati |
| `Tab` / `S-Tab` | i, n | Seleziona e va avanti / indietro |
| `C-q` | i, n | Manda tutti i risultati alla quickfix |
| `M-q` | i, n | Manda i selezionati alla quickfix |
| `C-l` | i | Completa un tag |
| `C-w` | i | Cancella la parola precedente |
| `C-/` (i), `?` (n) | i, n | Mostra i tasti |
| `C-c` (i), `Esc` (n) | i, n | Chiude (da inserimento: `Esc` due volte) |

## Autocompletamento (blink.cmp)

In modalità inserimento.

| Tasto | Azione |
|---|---|
| `C-Spazio` | Apre il menu, poi mostra/nasconde la documentazione |
| `C-n` / `C-p`, `↓` / `↑` | Suggerimento successivo / precedente |
| `C-y` | Conferma |
| `C-e` | Annulla |
| `C-b` / `C-f` | Scorre la documentazione su / giù |
| `Tab` / `S-Tab` | Campo successivo / precedente dello snippet |
| `C-k` | Mostra/nasconde la firma della funzione |

## Finestra AI (Gen)

| Tasto | Azione |
|---|---|
| `C-Invio` | Accetta la risposta |
| `C-r` | Riprova |
| `q` | Chiude |

## Gestore dei server LSP (`:Mason`)

| Tasto | Azione |
|---|---|
| `Invio` | Espande il pacchetto |
| `i` | Installa |
| `u` / `U` | Aggiorna il pacchetto / tutti |
| `c` / `C` | Controlla la versione del pacchetto / di tutti |
| `X` | Disinstalla |
| `C-c` | Annulla l'installazione |

## Predefinite di Neovim 0.13

### Codice e LSP

| Tasto | Mod. | Azione |
|---|---|---|
| `grn` | n | Rinomina il simbolo |
| `gra` | n, v | Azioni sul codice |
| `grr` | n | Riferimenti |
| `gri` | n | Implementazione |
| `grt` | n | Definizione del tipo |
| `grx` | n | Esegue il codelens |
| `gO` | n | Simboli del documento |
| `C-s` | i | Firma della funzione |
| `C-w d` | n | Mostra la diagnostica sotto il cursore |
| `[d` / `]d` | n | Diagnostica precedente / successiva |
| `[D` / `]D` | n | Prima / ultima diagnostica |
| `gcc` | n | Commenta/decommenta la riga |
| `gc` | n, v | Commenta/decommenta (in normale + movimento) |
| `an` / `in` | v | Seleziona il nodo esterno / interno |
| `[n` / `]n` | v | Seleziona il nodo precedente / successivo |
| `[N` / `]N` | v | Seleziona il nodo fratello precedente / successivo |

### Navigazione tra elenchi

La maiuscola va al primo / all'ultimo.

| Tasto | Azione |
|---|---|
| `[b` `]b` `[B` `]B` | Buffer |
| `[q` `]q` `[Q` `]Q` | Quickfix |
| `[l` `]l` `[L` `]L` | Location list |
| `[t` `]t` `[T` `]T` | Tag |
| `[a` `]a` `[A` `]A` | File passati come argomenti |
| `[C-q` `]C-q` | File precedente / successivo nella quickfix |
| `[C-l` `]C-l` | File precedente / successivo nella location list |
| `[C-t` `]C-t` | Tag precedente / successivo nell'anteprima |

### Altro

| Tasto | Mod. | Azione |
|---|---|---|
| `[Spazio` / `]Spazio` | n | Aggiunge una riga vuota sopra / sotto |
| `gx` | n, v | Apre il file o link sotto il cursore |
| `Y` | n | Copia fino a fine riga |
| `&` | n | Ripete l'ultima sostituzione |
| `C-l` | n | Ridisegna e toglie l'evidenziazione della ricerca |
| `*` / `#` | v | Cerca la selezione in avanti / indietro |
| `@` | v | Esegue una macro sulle righe selezionate |

## Comandi base di Vim

Selezione dei più usati; elenco completo con `:help index`.

| Tasto | Azione |
|---|---|
| `i` / `a` | Inserisce prima / dopo il cursore |
| `I` / `A` | Inserisce a inizio / fine riga |
| `o` / `O` | Nuova riga sotto / sopra |
| `Esc` | Torna in modalità normale |
| `v` / `V` / `C-v` | Selezione a caratteri / righe / blocco |
| `h` `j` `k` `l` | Sinistra, giù, su, destra |
| `w` / `b` / `e` | Parola successiva / precedente / fine parola |
| `0` / `^` / `$` | Inizio riga / primo carattere / fine riga |
| `gg` / `G` | Inizio / fine file |
| `C-d` / `C-u` | Mezza pagina giù / su |
| `C-o` / `C-i` | Posizione precedente / successiva |
| `%` | Parentesi corrispondente |
| `dd` / `yy` | Taglia / copia la riga |
| `p` / `P` | Incolla dopo / prima |
| `x` | Cancella il carattere |
| `ciw` / `diw` | Cambia / cancella la parola |
| `u` / `C-r` | Annulla / ripristina |
| `.` | Ripete l'ultima modifica |
| `>>` / `<<` | Aumenta / riduce il rientro |
| `/testo`, poi `n` / `N` | Cerca, poi successivo / precedente |
| `qa` … `q`, poi `@a` | Registra la macro `a`, poi la esegue |
| `C-w s` / `C-w v` | Divide in orizzontale / verticale |
| `C-w h/j/k/l` | Si sposta tra le finestre |
| `C-w q` / `C-w =` | Chiude la finestra / pareggia le dimensioni |
| `gt` / `gT` | Scheda successiva / precedente |
| `C-\ C-n` | Esce dalla modalità terminale (vedi nota) |
| `:w` / `:q` / `:wq` / `:q!` | Salva / esce / salva ed esce / esce senza salvare |

> **Nota:** `C-\` è anche il tasto di toggleterm. Nel suo terminale, per usare
> `C-\ C-n` vanno premuti in rapida successione, altrimenti il terminale si chiude.
