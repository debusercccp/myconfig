#!/usr/bin/env python3
"""Allenatore per l'esame di Computational Tools and Scripting (Bash).

Genera esercizi casuali sul modello degli esami di prova (16/10/2026 A, B, C)
e sugli argomenti delle 4 slide. Le soluzioni dei comandi vengono calcolate
eseguendo davvero i comandi con Bash in una directory temporanea.

Uso:  python3 esercizi.py
"""
import os
import posixpath
import random
import subprocess
import sys
import tempfile

try:
    import readline  # noqa: F401  (frecce e storico nell'input)
except ImportError:
    pass

# ---------------------------------------------------------------- utilità

_C = dict(r="\033[31m", g="\033[32m", y="\033[33m", b="\033[34m", m="\033[35m",
          c="\033[36m", B="\033[1m", d="\033[2m", x="\033[0m")
if not sys.stdout.isatty():
    _C = {k: "" for k in _C}


def col(s, *k):
    return "".join(_C[i] for i in k) + str(s) + _C["x"]


ENV = dict(os.environ, LC_ALL="C")


def run(cmd, cwd):
    """Esegue cmd con bash in cwd; restituisce (output, exit status)."""
    p = subprocess.run(["bash", "-c", cmd], cwd=cwd, env=ENV, text=True, stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=10)
    return p.stdout, p.returncode


def norm_lines(text):
    """Righe non vuote con gli spazi (tab compresi) compressi in uno solo."""
    return [" ".join(l.split()) for l in text.splitlines() if l.strip()]


def split_pipeline(cmd):
    """Divide un comando sui | di primo livello (non dentro apici, non ||)."""
    parts, cur, q = [], "", None
    for i, ch in enumerate(cmd):
        if q:
            cur += ch
            if ch == q:
                q = None
        elif ch in "'\"":
            q = ch
            cur += ch
        elif ch == "|" and cmd[i + 1:i + 2] != "|" and cmd[i - 1:i] != "|":
            parts.append(cur.strip())
            cur = ""
        else:
            cur += ch
    parts.append(cur.strip())
    return parts


def indent(text, n=6):
    lines = text.rstrip("\n").splitlines()
    if not lines:
        return " " * n + col("(nessuna riga stampata)", "d")
    return "\n".join(" " * n + l.expandtabs(8) for l in lines)


class Quit(Exception):
    pass


def ask_line(prompt="  > "):
    try:
        s = input(prompt)
    except EOFError:
        raise Quit
    if s.strip().lower() in ("q", "quit", "esci"):
        raise Quit
    return s


def ask_block():
    """Legge più righe; termina con una riga vuota. Prima riga vuota = nessun output."""
    print(col("  (scrivi l'output riga per riga, riga vuota per finire;", "d"))
    print(col("   se il comando non stampa nulla premi subito Invio; ? = mostra soluzione, q = esci)", "d"))
    lines = []
    while True:
        s = ask_line()
        if not s.strip():
            break
        if not lines and s.strip() == "?":
            return None
        if not lines and s.strip().lower() in ("nessuna", "niente", "vuoto", "nulla"):
            break
        lines.append(s)
    return "\n".join(lines)


def verdict(ok):
    print(col("  ✔ Corretto!", "g", "B") if ok else col("  ✘ Sbagliato.", "r", "B"))
    return ok


# ---------------------------------------------------------------- dataset

class Dataset:
    def __init__(self, name, desc, cols, rows):
        self.name, self.desc, self.cols, self.rows = name, desc, cols, rows
        self.file = name + ".tsv"

    @property
    def n(self):
        return len(self.rows)

    @property
    def ncols(self):
        return len(self.cols)

    def text(self):
        return "".join("\t".join(map(str, r)) + "\n" for r in self.rows)

    def values(self, i):
        return [r[i - 1] for r in self.rows]

    def cats(self):
        return [i for i, (_, k) in enumerate(self.cols, 1) if k == "cat"]

    def nums(self):
        return [i for i, (_, k) in enumerate(self.cols, 1) if k == "num"]

    def show(self):
        print(col(f"\n  Considera il file separato da TAB {self.file}:\n", "B"))
        widths = [max(len(str(v)) for v in self.values(i)) for i in range(1, self.ncols + 1)]
        for r in self.rows:
            print("        " + "   ".join(str(v).rjust(w) if isinstance(v, int) else str(v).ljust(w)
                                         for v, w in zip(r, widths)))
        print(col(f"\n  Campi: {self.desc}", "d"))

    def write(self, d):
        with open(os.path.join(d, self.file), "w") as f:
            f.write(self.text())


def _dup(rng, rows, i):
    """Rende uguale il campo i di due righe, per avere duplicati."""
    a, b = rng.sample(range(len(rows)), 2)
    rows[b][i] = rows[a][i]


def gen_variants(rng):
    rows = []
    for _ in range(rng.choice([6, 7])):
        ref, alt = rng.sample("ACGT", 2)
        rows.append([rng.choice(["chr1", "chr1", "chr2", "chr2", "chr3", "chrX"]),
                     rng.randrange(20, 400, 5), ref, alt, rng.randint(3, 60), ""])
    if rng.random() < .5:
        rows.sort(key=lambda r: (r[0], r[1]))
    _dup(rng, rows, 4)
    for r in rows:
        r[5] = "PASS" if r[4] >= 20 else "LOW"
    return Dataset("variants",
                   "cromosoma, posizione, allele di riferimento, allele alternativo, qualità, stato",
                   [("chrom", "cat"), ("pos", "num"), ("ref", "cat"), ("alt", "cat"),
                    ("qual", "num"), ("status", "cat")], rows)


def gen_samples(rng):
    n = rng.choice([6, 7])
    groups = ["control", "treated"] * 4
    rng.shuffle(groups)
    rows = [[f"S0{i}", groups[i - 1], rng.choice(["blood", "liver", "brain"]), rng.randint(5, 25)]
            for i in range(1, n + 1)]
    _dup(rng, rows, 3)
    return Dataset("samples", "id campione, gruppo, tessuto, numero di read (milioni)",
                   [("id", "id"), ("group", "cat"), ("tissue", "cat"), ("reads", "num")], rows)


def gen_genes(rng):
    names = [f"gene{c}" for c in "ABCDE"]
    names.insert(rng.randint(1, 5), rng.choice(names[:4]))
    rows = []
    for g in names:
        s = rng.randrange(20, 400, 5)
        rows.append([g, rng.choice(["chr1", "chr2", "chr3", "chrX"]), s,
                     s + rng.randrange(30, 100, 5), rng.choice("+-")])
    return Dataset("genes", "nome gene, cromosoma, inizio, fine, strand",
                   [("name", "cat"), ("chrom", "cat"), ("start", "num"), ("end", "num"),
                    ("strand", "cat")], rows)


def gen_kmers(rng):
    rows = [[rng.randint(1, 20), "".join(rng.choice("ACGT") for _ in range(6))]
            for _ in range(rng.choice([6, 7]))]
    _dup(rng, rows, 1)
    return Dataset("kmers", "conteggio, sequenza (k-mer)", [("count", "num"), ("seq", "cat")], rows)


GENERATORS = [gen_variants, gen_samples, gen_genes, gen_kmers]


def random_dataset(rng):
    return rng.choice(GENERATORS)(rng)


# ---------------------------------------------------------------- domande

class Question:
    """Domanda generica: text() la descrive, ask() interroga e restituisce True/False."""
    ds = None

    def ask(self):
        raise NotImplementedError


class OutputQ(Question):
    """'Scrivi l'output esatto del comando'."""

    def __init__(self, ds, cmd, setup=None, intro=None):
        self.ds, self.cmd, self.setup, self.intro = ds, cmd, setup, intro

    def _sandbox_run(self, cmd):
        with tempfile.TemporaryDirectory() as d:
            if self.ds:
                self.ds.write(d)
            if self.setup:
                run(self.setup, d)
            return run(cmd, d)[0]

    def expected(self):
        return self._sandbox_run(self.cmd)

    def ask(self):
        if self.intro:
            print("  " + self.intro)
        print(col("  Scrivi l'output esatto del comando:", "B"))
        print(col(f"      $ {self.cmd}", "c", "B"))
        exp = self.expected()
        ans = ask_block()
        ok = ans is not None and norm_lines(ans) == norm_lines(exp)
        verdict(ok)
        self.explain(exp)
        return ok

    def explain(self, exp):
        print(col("  Output corretto:", "y"))
        print(indent(exp))
        if "\t" in exp:
            print(col("  (colonne separate da TAB: cut, sort, grep e sed mantengono i TAB originali)", "d"))
        elif any(" " in l for l in exp.splitlines()) and "awk" in self.cmd:
            print(col("  (awk con print a, b usa lo spazio come separatore di output: OFS)", "d"))
        parts = split_pipeline(self.cmd)
        if len(parts) > 1 and ";" not in self.cmd:
            print(col("  Passo per passo:", "y"))
            for i in range(1, len(parts)):
                sub = " | ".join(parts[:i])
                print(col(f"    $ {sub}", "c"))
                print(indent(self._sandbox_run(sub), 8))


class TextQ(Question):
    """Risposta su una riga; accepted è un insieme di risposte normalizzate accettate."""

    def __init__(self, text, accepted, shown, note=None, normalize=None, ds=None):
        self.text, self.accepted, self.shown, self.note = text, accepted, shown, note
        self.normalize = normalize or (lambda s: " ".join(s.lower().split()).rstrip("/") or s)
        self.ds = ds

    def ask(self):
        print("  " + self.text.replace("\n", "\n  "))
        print(col("  (? = mostra soluzione, q = esci)", "d"))
        a = ask_line()
        ok = a.strip() != "?" and self.normalize(a) in {self.normalize(x) for x in self.accepted}
        verdict(ok)
        print(col("  Risposta: ", "y") + self.shown)
        if self.note:
            print(col("  " + self.note, "d"))
        return ok


class MCQ(Question):
    def __init__(self, text, right, wrong, note=None, rng=random):
        self.text, self.note = text, note
        self.opts = [right] + list(wrong)
        rng.shuffle(self.opts)
        self.right = self.opts.index(right)

    def ask(self):
        print("  " + col(self.text, "B"))
        for i, o in enumerate(self.opts):
            print(f"    {'abcd'[i]}) {o}")
        while True:
            a = ask_line("  scelta > ").strip().lower()
            if a in "abcd"[:len(self.opts)] and len(a) == 1:
                break
            print(col("  scrivi a, b, c o d", "d"))
        ok = verdict("abcd".index(a) == self.right)
        if not ok:
            print(col(f"  Risposta giusta: {'abcd'[self.right]}) {self.opts[self.right]}", "y"))
        if self.note:
            print(col("  " + self.note, "d"))
        return ok


# ---------------------------------------------------------------- Esercizio 1: file system

USERS = ["alice", "bob", "carol", "dana", "elia", "fede"]


def q_path(rng):
    u, u2 = rng.sample(USERS, 2)
    proj = rng.choice(["project", "analysis", "thesis", "lab"])
    sub = rng.choice(["data", "raw", "results"])
    other = rng.choice([o for o in ["archive", "scripts", "docs", "plots"]])
    cwd = f"/home/{u}/{proj}/{sub}"
    rel = rng.choice([f"../{other}", "..", "../..", f"./notes.txt", f"../{other}/../{sub}",
                      f"~/{other}", f"../../../{u2}/notes.txt", f"~/../{u2}", f"../{other}/run.sh",
                      f"../../{proj}/{other}/x.tsv", "~", f"./../../{proj}"])
    home = f"/home/{u}"
    target = home + rel[1:] if rel.startswith("~") else posixpath.join(cwd, rel)
    ans = posixpath.normpath(target)
    return TextQ(f"La directory corrente è {col(cwd, 'c')} (utente {u}).\n"
                 f"Quale percorso assoluto identifica {col(rel, 'c', 'B')} ?",
                 {ans}, ans, note="'..' = directory padre, '.' = directory corrente, '~' = home dell'utente.")


def q_cd(rng):
    u = rng.choice(USERS)
    start = f"/home/{u}/project/data"
    steps = rng.sample(["cd ..", "cd ../scripts", "cd /tmp", "cd", "cd -", "cd ~/project",
                        "cd results", "cd ../..", "cd ./data"], 3)
    cwd, old = start, None
    home = f"/home/{u}"
    for s in steps:
        arg = s[3:].strip()
        if arg == "":
            new = home
        elif arg == "-":
            new = old or cwd
        elif arg.startswith("~"):
            new = home + arg[1:]
        else:
            new = posixpath.normpath(posixpath.join(cwd, arg))
        old, cwd = cwd, new
    lines = "\n".join(f"      $ {s}" for s in steps)
    return TextQ(f"La directory corrente è {col(start, 'c')} (utente {u}) e tutte le directory esistono.\n"
                 f"Dopo questi comandi, cosa stampa {col('pwd', 'c')}?\n{col(lines, 'c')}",
                 {cwd}, cwd, note="cd senza argomenti → home; cd - → directory precedente.")


GLOB_SETS = [
    (["sample1.fastq", "sample2.fastq", "sample10.fastq", "sampleA.fastq", "samples.tsv", "notes.txt",
      ".config"],
     ["sample?.fastq", "sample*.fastq", "sample??.fastq", "*.t*", "sample[12].fastq", "sample[!1].fastq",
      "*", ".*", "sample[[:digit:]]*", "*[[:upper:]]*", "sample[0-9][0-9].fastq", "s*s.*"]),
    (["samp1_R1.fastq", "samp1_R2.fastq", "samp2_R1.fastq", "samp2_R2.fastq", "samp10_R1.fastq",
      "sampA_R1.fastq", "notes.txt", ".project.conf"],
     ["samp1_*", "*_R2.fastq", "samp?_R1.fastq", "samp??_R1.fastq", "samp[12]_R1.fastq",
      "samp[!12]_R1.fastq", "samp[[:digit:]]_R1.fastq", "*1*", "*.conf", "samp*_R[12].fastq", "?otes.*"]),
    (["reads_01.fq.gz", "reads_02.fq.gz", "reads_10.fq", "reads_A.fq.gz", "README.md", "run.sh",
      ".hidden"],
     ["*.gz", "reads_0?.fq.gz", "reads_?.fq*", "*.fq", "reads_[01]*", "[[:upper:]]*", "*.*.*",
      "reads_[!0]*", "r*", "*_??.fq*"]),
]


def q_glob(rng):
    files, pats = rng.choice(GLOB_SETS)
    pat = rng.choice(pats)
    with tempfile.TemporaryDirectory() as d:
        for f in files:
            open(os.path.join(d, f), "w").close()
        out, _ = run(f"printf '%s\\n' {pat}", d)
    res = out.split()
    nomatch = res == [pat]
    norm = lambda s: " ".join(sorted(s.replace(",", " ").split()))
    acc = {" ".join(res)}
    if nomatch:
        acc |= {"nessuno", "nessuna"}
    note = ("Nessun file corrisponde: Bash passa il pattern invariato al comando." if nomatch else
            "* = qualsiasi sequenza, ? = un carattere, [..] = un carattere dell'insieme, "
            "[!..] = fuori dall'insieme. I file nascosti (.) vanno indicati esplicitamente.")
    return TextQ(f"La directory corrente contiene (ls -a):\n    {col('  '.join(files), 'c')}\n"
                 f"In quali nomi si espande il glob {col(pat, 'c', 'B')} ? (nomi separati da spazio)",
                 acc, " ".join(res), note=note, normalize=norm)


def q_brace(rng):
    pat = rng.choice(["samp{1,2,A}_R1.fastq", "{A,C}{G,T}", "file{1..3}.txt", "s{1..2}_{R1,R2}.fq",
                      "chr{1..3}.{bed,vcf}", "run{08..10}.log", "{x,y}{1..2}"])
    with tempfile.TemporaryDirectory() as d:
        out, _ = run(f"echo {pat}", d)
    out = out.strip()
    return TextQ(f"Cosa stampa {col('echo ' + pat, 'c', 'B')} ?", {out}, out,
                 note="La brace expansion genera stringhe, anche se i file non esistono.")


FILE_PERMS = ["rw-r-----", "rw-r--r--", "rwxr-x---", "rw-rw-r--", "rwx------", "rw-------",
              "r--r--r--", "rwxr-xr-x", "rw-rw----", "rw----r--"]
DIR_PERMS = ["rwxr-x---", "rwxr-xr-x", "rwx------", "rwxrwx---", "rwx--x---", "rwxr-----", "rwxrwxr-x",
             "rwx-wx---"]
CLASSES = "ugo"


def _who(perm, need):
    return "".join(c for i, c in enumerate(CLASSES) if all(x in perm[3 * i:3 * i + 3] for x in need))


def _letters(s):
    s = s.lower()
    if s.strip() in ("nessuno", "-", "none", "0"):
        return ""
    return "".join(c for c in CLASSES if c in s)


def _listing(rng, t, perm, u):
    name = {"-": rng.choice(["variants.tsv", "notes.txt", "run.sh", "reads.fastq"]),
            "d": rng.choice(["results", "data", "archive"])}[t]
    size = rng.choice([96, 168, 2048, 512]) if t == "-" else 96
    return name, f"{t}{perm} 1 {u} lab {size} Oct 7 10:{rng.randint(10, 59)} {name}"


def q_perm(rng):
    u = rng.choice(USERS)
    if rng.random() < .55:
        perm = rng.choice(FILE_PERMS)
        name, line = _listing(rng, "-", perm, u)
        what, need = rng.choice([("leggere", "r"), ("modificare", "w"), ("eseguire", "x")])
        text = f"Quali classi di utenti possono {col(what, 'B')} il file {name}?"
    else:
        perm = rng.choice(DIR_PERMS)
        name, line = _listing(rng, "d", perm, u)
        what, need = rng.choice([("listare ed entrare in", "rx"), ("creare o rimuovere file in", "wx"),
                                 ("attraversare (entrare in)", "x")])
        text = f"Quali classi di utenti possono {col(what, 'B')} la directory {name}?"
    ans = _who(perm, need)
    return TextQ(f"Considera il listing:\n      {col(line, 'c')}\n{text}\n"
                 f"Rispondi con le lettere u (owner {u}), g (gruppo lab), o (altri), es. 'ug', oppure 'nessuno'.",
                 {ans or "nessuno"}, ans or "nessuno",
                 note="File: r=leggere, w=modificare, x=eseguire. Directory: r=listare, w=aggiungere/rimuovere "
                      "voci, x=entrare. Listare+entrare richiede r+x, creare/rimuovere richiede w+x.",
                 normalize=_letters)


def q_type(rng):
    u = rng.choice(USERS)
    kind = rng.choice(["-", "d", "l"])
    if kind == "l":
        line = f"lrwxrwxrwx 1 {u} lab 9 Oct 7 10:16 current.tsv -> genes.tsv"
        acc, shown = {"link", "symbolic link", "link simbolico", "collegamento simbolico", "symlink"}, \
            "link simbolico (l)"
    elif kind == "d":
        line = f"drwxr-x--- 2 {u} lab 96 Oct 7 10:17 results"
        acc, shown = {"directory", "dir", "cartella"}, "directory (d)"
    else:
        line = f"-rw-r----- 1 {u} lab 168 Oct 7 10:15 genes.tsv"
        acc, shown = {"file", "regular file", "file regolare", "file normale"}, "file regolare (-)"
    return TextQ(f"Che tipo di oggetto è quello del listing seguente (file / directory / link)?\n"
                 f"      {col(line, 'c')}", acc, shown,
                 note="Primo carattere: - file regolare, d directory, l link simbolico (c, b, p, s per il sistema).")


def _apply_chmod(perm, op):
    i = max(op.find("+"), op.find("-"))
    who, sign, what = op[:i], op[i], op[i + 1:]
    p = list(perm)
    for c in who:
        base = 3 * CLASSES.index(c)
        for j, bit in enumerate("rwx"):
            if bit in what:
                p[base + j] = bit if sign == "+" else "-"
    return "".join(p)


def q_chmod(rng):
    perm = rng.choice(FILE_PERMS)
    op = rng.choice(["u+x", "g+w", "o-r", "go-rwx", "g-r", "o+r", "u-w", "g+x", "go+r", "ug+x", "o-rwx"])
    new = _apply_chmod(perm, op)
    while new == perm and rng.random() < .7:
        op = rng.choice(["u+x", "g+w", "o-r", "go-rwx", "g-r", "o+r", "u-w", "g+x", "go+r", "ug+x", "o-rwx"])
        new = _apply_chmod(perm, op)
    norm = lambda s: s.strip().replace("–", "-")[-9:]
    return TextQ(f"Il file analysis.sh ha permessi {col('-' + perm, 'c')}.\n"
                 f"Quali permessi ha dopo {col('chmod ' + op + ' analysis.sh', 'c', 'B')} ? (es. -rwxr-x---)",
                 {"-" + new}, "-" + new, normalize=norm,
                 note="chmod CHI(u/g/o) OPERAZIONE(+/-) PERMESSI(r/w/x).")


def q_prompt(rng):
    u = rng.choice(USERS + ["root"])
    host = rng.choice(["sequencer", "cluster", "laptop", "server01", "biolab"])
    d = rng.choice(["/data/run42", "~", "~/project/data", "/tmp", "/home/shared"])
    sign = "#" if u == "root" else "$"
    prompt = f"{u}@{host}:{d}{sign}"
    field = rng.choice(["utente", "macchina", "directory", "tipo"])
    home = "/root" if u == "root" else f"/home/{u}"
    if field == "utente":
        acc, shown = {u}, u
    elif field == "macchina":
        acc, shown = {host}, host
    elif field == "directory":
        full = home + d[1:] if d.startswith("~") else d
        acc, shown = {d, full}, f"{d}  (= {full})" if d != full else d
    else:
        acc = {"root", "amministratore", "admin", "#"} if sign == "#" else \
            {"regolare", "normale", "utente normale", "utente regolare", "regular", "regular user", "$"}
        shown = "root / amministratore (#)" if sign == "#" else "utente regolare ($)"
    label = {"utente": "l'utente", "macchina": "la macchina", "directory": "la directory corrente",
             "tipo": "il tipo di utente"}[field]
    return TextQ(f"Considera il prompt {col(prompt, 'c', 'B')}\nQual è {col(label, 'B')}"
                 f"{' (regolare o root)' if field == 'tipo' else ''}?", acc, shown,
                 note="Formato: utente@macchina:directory$  ($ utente regolare, # root).")


EX1 = [q_path, q_cd, q_glob, q_brace, q_perm, q_type, q_chmod, q_prompt]


# ---------------------------------------------------------------- Esercizio 2: cut, sort, uniq, head, tail, wc

def _cols(rng, ds, k=None, avoid=()):
    pool = [i for i in range(1, ds.ncols + 1) if i not in avoid]
    k = k or rng.choice([1, 2]) if len(pool) > 1 else 1
    return ",".join(map(str, sorted(rng.sample(pool, min(k, len(pool))))))


def _cat(rng, ds):
    return rng.choice(ds.cats())


def _num(rng, ds):
    return rng.choice(ds.nums())


def ex2_templates(rng, ds):
    F, n = ds.file, ds.n
    a = rng.randint(3, n - 1)
    b = rng.randint(1, min(3, a - 1))
    c, k = _cat(rng, ds), _num(rng, ds)
    other = [i for i in ds.cats() if i != c]
    return [
        f"cut -f {c} {F} | sort -u",
        f"cut -f {c} {F} | sort | uniq -d",
        f"cut -f {','.join(map(str, sorted([c, rng.choice(other)])))} {F} | sort | uniq -d" if other else f"cut -f {c} {F} | sort | uniq -d",
        f"head -{a} {F} | tail -{b} | cut -f {_cols(rng, ds)}",
        f"tail -{a} {F} | head -{b} | cut -f {_cols(rng, ds)}",
        f"sort -k {k} -n {F} | head -{b + 1} | cut -f {_cols(rng, ds, 2, ())}",
        f"sort -k {k} -nr {F} | head -{b + 1} | cut -f 1,{k}",
        f"cut -f {c} {F} | sort -r | uniq",
        f"cut -f {c} {F} | uniq -d | sort",
        f"cut -f {c} {F} | sort -u | wc -l",
        f"tail -n +{a} {F} | cut -f {_cols(rng, ds)}",
        f"sort -k {k} {F} | head -{b + 1} | cut -f 1,{k}",
        f"cut -f {k} {F} | sort -n | tail -1",
        f"cut -f {k} {F} | sort | head -{b + 1}",
        f"sort -k {c} {F} | sort -k {k} -n | head -{b + 1}",
        f"head -{a} {F} | cut -f {c} | sort | uniq",
    ]


def _pick_cmd(rng, ds, cmds):
    """Sceglie un comando, evitando (quasi sempre) quelli che non stampano nulla."""
    rng.shuffle(cmds)
    for cmd in cmds:
        with tempfile.TemporaryDirectory() as d:
            ds.write(d)
            out, _ = run(cmd, d)
        if norm_lines(out) or rng.random() < .15:
            return cmd
    return cmds[0]


def q_ex2(rng, ds):
    return OutputQ(ds, _pick_cmd(rng, ds, ex2_templates(rng, ds)))


# ---------------------------------------------------------------- Esercizio 3: grep, sed, awk

REPL = {"PASS": "OK", "LOW": "REVIEW", "treated": "stimulated", "control": "ctrl", "blood": "BLOOD",
        "liver": "hepatic", "brain": "neural", "+": "forward", "-": "reverse", "chr1": "chrom1",
        "chr2": "chrom2", "chr3": "chrom3", "chrX": "chromX"}


def _repl(v):
    return REPL.get(v, v.lower() if v.upper() == v and not v.startswith("chr") else v.upper())


def _re(v):
    """Rende letterali + e - dentro una regex estesa."""
    return {"+": "[+]", "-": "[-]"}.get(v, v)


def _prefix_pattern(rng, ds):
    vals = [str(v) for v in ds.values(1)]
    p = os.path.commonprefix(vals)
    nxt = sorted({v[len(p)] for v in vals if len(v) > len(p)})
    if not nxt:
        return None
    return p, "".join(sorted(rng.sample(nxt, min(len(nxt), rng.choice([1, 2, 3])))))


def _sedval(rng, ds, c):
    v = str(rng.choice(ds.values(c)))
    return v, (v + "$" if c == ds.ncols else v)


def grep_templates(rng, ds):
    F = ds.file
    c = _cat(rng, ds)
    v = str(rng.choice(ds.values(c)))
    vs = sorted({str(x) for x in ds.values(c)})
    v1, v2 = (rng.sample(vs, 2) if len(vs) > 1 else (vs[0], vs[0]))
    cmds = [f"grep -v -w {v} {F} | cut -f {_cols(rng, ds)}",
            f"grep -c {v[1:4] if len(v) > 4 else v} {F}",
            f"grep -w {v} {F} | cut -f 1,{_num(rng, ds)}",
            f"grep -E '{_re(v1)}|{_re(v2)}' {F} | cut -f 1",
            f"grep -n {v} {F} | cut -f 1"]
    pp = _prefix_pattern(rng, ds)
    if pp:
        p, ch = pp
        cmds.append(f"grep -E '^{p}[{ch}][[:space:]]' {F}")
        last = ds.ncols
        if ds.cols[last - 1][1] == "cat" and last > 2:
            lv = rng.choice(ds.values(last))
            cmds.append(f"grep -E '^{p}[{ch}].*[[:space:]]{_re(lv)}$' {F}")
    if ds.name == "kmers":
        s = rng.choice(ds.values(2))
        i = rng.randint(0, 3)
        cmds += [f"grep '{s[i]}.{s[i + 2]}' {F}", f"grep '[{s[0]}{s[3]}]{s[1]}{s[2]}' {F}",
                 f"grep '{s[-2]}$' {F}"]
    return cmds


def sed_templates(rng, ds):
    F, n = ds.file, ds.n
    c = _cat(rng, ds)
    v, addr = _sedval(rng, ds, c)
    c2 = rng.choice([i for i in ds.cats() if i != c] or [c])
    v2, _ = _sedval(rng, ds, c2)
    a = rng.randint(1, n - 2)
    b = rng.randint(a + 1, n)
    seq = "".join(rng.choice("ACGT") for _ in range(8))
    dn = seq[rng.randint(0, 6):][:2]
    cmds = [f"sed -n '/{addr}/s/{v}/{_repl(v)}/p' {F}",
            f"sed -n '/{addr}/s/{v2}/{_repl(v2)}/p' {F}",
            f"sed -n '{a},{b}p' {F} | cut -f {_cols(rng, ds)}",
            f"sed '{a}d' {F} | cut -f {_cols(rng, ds)}",
            f"sed '/{addr}/d' {F} | cut -f {_cols(rng, ds)}",
            f"sed -n '$p' {F}",
            f"sed '$d' {F} | tail -2 | cut -f 1",
            f"sed -e '1d' -e 's/{v}/{_repl(v)}/' {F} | cut -f 1,{c}",
            f"sed -n '{a}p' {F}",
            f"sed 'p' {F} | head -{rng.randint(2, 4)} | cut -f 1",
            f"echo {seq} | sed 's/{dn}/{dn.lower()}/'",
            f"echo {seq} | sed 's/{dn}/{dn.lower()}/g'",
            f"echo {seq} | sed 'y/ACGT/TGCA/'",
            f"echo {seq[:5]} | sed -e 's/A/T/g' -e 's/T/A/g'",
            f"cut -f 1,{_num(rng, ds)} {F} | sed 's/[0-9]/N/' | head -3",
            f"cut -f 1,{_num(rng, ds)} {F} | sed 's/[0-9]/N/g' | head -3"]
    return cmds


def awk_templates(rng, ds):
    F = ds.file
    k = _num(rng, ds)
    c = _cat(rng, ds)
    t = rng.choice(ds.values(k))
    vals = sorted({str(x) for x in ds.values(c)})
    va, vb = (rng.sample(vals, 2) if len(vals) > 1 else (vals[0], vals[0]))
    second = 2 if ds.ncols > 1 else 1
    cmds = [f"awk '${k} >= {t} {{count++; sum += ${k}}} END {{print count, sum}}' {F}",
            f"awk '${k} < {t} {{count++}} END {{print count}}' {F}",
            f"awk '{{cnt[${c}]++}} END {{print cnt[\"{va}\"], cnt[\"{vb}\"]}}' {F}",
            f"awk '${c} == \"{va}\" {{print $1, ${k}}}' {F}",
            f"awk 'NR > {rng.randint(1, 3)} && ${k} < {t} {{print NR, $1}}' {F}",
            f"awk '{{if (${k} >= {t}) print $1, \"high\"; else print $1, \"low\"}}' {F}",
            f"awk 'BEGIN {{OFS=\"{rng.choice(['-', ':', ' -> '])}\"}} {{print ${second}, $1}}' {F} | head -3",
            f"awk '{{if (++seen[${c}] == 2) print ${c}}}' {F}",
            f"awk '{{tot += ${k}}} END {{print tot}}' {F}",
            f"grep {va} {F} | awk '{{t += ${k}}} END {{print t}}'",
            f"awk '{{print NR, NF}}' {F} | tail -2",
            f"awk '${c} ~ /{_re(va[:2])}/ {{print $1}}' {F}",
            f"awk '${c} != \"{va}\" && ${k} > {t} {{print $0}}' {F}"]
    if ds.name == "genes":
        L = rng.choice([40, 50, 60, 70])
        cmds.append(f"awk -F '\\t' '{{len=$4-$3; if (len >= {L}) total+=len}} END {{print total}}' {F}")
    return cmds


def q_grep(rng, ds):
    return OutputQ(ds, _pick_cmd(rng, ds, grep_templates(rng, ds)))


def q_sed(rng, ds):
    return OutputQ(ds, _pick_cmd(rng, ds, sed_templates(rng, ds)))


def q_awk(rng, ds):
    return OutputQ(ds, _pick_cmd(rng, ds, awk_templates(rng, ds)))


def q_ex3(rng, ds):
    return rng.choice([q_grep, q_sed, q_awk])(rng, ds)


# ---------------------------------------------------------------- Redirezioni e liste di comandi

def q_redir(rng, ds):
    F = ds.file
    c = _cat(rng, ds)
    v = str(rng.choice(ds.values(c)))
    w1, w2, w3 = rng.sample(["first", "second", "third", "alpha", "beta", "start", "end"], 3)
    o1, o2 = rng.choice([(">>", ">>"), (">", ">>"), (">>", ">")])
    cmd = rng.choice([
        f"echo {w1} > log.txt; echo {w2} {o1} log.txt; echo {w3} {o2} log.txt; cat log.txt",
        f"ls {F} missing.txt > out.txt 2> /dev/null; cat out.txt",
        f"ls {F} missing.txt 2> err.txt > out.txt; wc -l < err.txt",
        f"wc -l < {F}",
        f"wc -l {F}",
        f"mkdir results && echo created || echo failed; mkdir results 2> /dev/null && echo created || echo failed",
        f"cd missing 2> /dev/null || echo 'not found'",
        f"grep -q {v} {F} && echo yes || echo no",
        f"grep -q zzz {F} && echo yes || echo no",
        f"grep -q zzz {F}; echo $?",
        f"grep -q {v} {F}; echo $?",
        f"grep zzz missing.tsv 2> /dev/null; echo $?",
        f"cat {F} {F} | wc -l",
        f"head -2 {F} > a.txt; tail -1 {F} >> a.txt; cut -f 1 a.txt",
        f"cut -f {c} {F} | sort -u > c.txt; wc -l < c.txt",
        f"echo {v} | wc -c",
        f"diff -q {F} {F} && echo same",
        f"cut -f 1 {F} > a.txt; head -3 a.txt > b.txt; diff -q a.txt b.txt > /dev/null || echo different",
        f"true ; echo A && echo B || echo C",
        f"false && echo A ; echo B || echo C",
        f"false || echo A && echo B",
    ])
    return OutputQ(ds, cmd)


# ---------------------------------------------------------------- Esercizio 4: script

def _ifblock(cond, body, indent_=""):
    lines = [f"{indent_}if {cond}", f"{indent_}then"] + [f"{indent_}    {b}" for b in body] + [f"{indent_}fi"]
    return lines


class Script:
    def __init__(self, name, lines, ds, invocations, outfile=None):
        self.name, self.text, self.ds = name, "\n".join(lines) + "\n", ds
        self.invocations, self.outfile = invocations, outfile

    def show(self):
        print(col(f"\n  Considera lo script eseguibile {self.name}:\n", "B"))
        for l in self.text.splitlines():
            print("        " + col(l, "c"))
        print()

    def execute(self, args):
        with tempfile.TemporaryDirectory() as d:
            self.ds.write(d)
            with open(os.path.join(d, self.name), "w") as f:
                f.write(self.text)
            os.chmod(os.path.join(d, self.name), 0o755)
            out, st = run(f"./{self.name} {args}", d)
            content = None
            if self.outfile and os.path.exists(os.path.join(d, self.outfile)):
                content = open(os.path.join(d, self.outfile)).read()
            return out, st, content


def make_script(rng, ds):
    F = ds.file
    k = _num(rng, ds)
    c = _cat(rng, ds)
    vals = sorted({str(x) for x in ds.values(c)}, key=str)
    nums = sorted(ds.values(k))
    kind = rng.choice(["select", "group", "count", "loop"])
    absent = {"variants": "chrY", "samples": "placebo", "genes": "geneZ", "kmers": "NNNNNN"}[ds.name]

    if kind == "select":
        shown = [i for i in range(1, ds.ncols + 1) if i != k][:2] + [k]
        prt = ", ".join(f"${i}" for i in shown)
        name = rng.choice(["select_records.sh", "filter.sh", "select_variants.sh"])
        lines = ["#!/bin/bash", ""] + \
            _ifblock('[ "$#" -ne 2 ]', ['echo "Usage: $0 FILE MIN_VALUE"', "exit 1"]) + \
            ["", "input=$1", "limit=$2", ""] + \
            _ifblock('[ ! -r "$input" ]', ['echo "Cannot read $input"', "exit 1"]) + \
            ["", f"awk -v n=$limit '${k} >= n {{print {prt}}}' \"$input\" > selected.tsv",
             "records=$(wc -l < selected.tsv)", "",
             "if [ $records -gt 0 ]", "then", '    echo "$records records saved"', "else",
             '    echo "No records saved"', "fi"]
        thr = rng.choice(nums[1:-1] or nums)
        inv = [(f"{F} {thr}", "ok"), (f"{F} {nums[-1] + 10}", "none"), (f"{F}", "usage"),
               (f"missing.tsv {thr}", "missing")]
        return Script(name, lines, ds, inv, outfile="selected.tsv"), kind

    if kind == "group":
        name = rng.choice(["group_report.sh", "report.sh", "summary.sh"])
        lines = ["#!/bin/bash", ""] + \
            _ifblock("[ $# -ne 2 ]", ['echo "Usage: $0 VALUE FILE"', "exit 1"]) + \
            ["", "value=$1", "input=$2", "",
             'if grep -qw "$value" "$input"', "then",
             f"    awk -v v=\"$value\" '${c} == v {{sum += ${k}; n++}} END {{print n, sum}}' \"$input\"",
             "else", '    echo "Value not found"', "    exit 2", "fi"]
        v = rng.choice(vals)
        inv = [(f"{v} {F}", "ok"), (f"{absent} {F}", "notfound"), (f"{v}", "usage")]
        if v not in "+-":
            inv.append((f"{F} {v}", "swapped"))
        return Script(name, lines, ds, inv), kind

    if kind == "count":
        name = rng.choice(["count_records.sh", "strand_count.sh", "tally.sh"])
        lines = ["#!/bin/bash", ""] + \
            _ifblock("[ $# -ne 2 ]", ['echo "Usage: $0 FILE VALUE"', "exit 1"]) + \
            ["", "input=$1", "value=$2", ""] + \
            _ifblock('[ ! -r "$input" ]', ['echo "Cannot read $input"', "exit 1"]) + \
            ["", f"count=$(awk -v s=\"$value\" '${c} == s {{n++}} END {{print n+0}}' \"$input\")", "",
             "if [ $count -eq 0 ]", "then", '    echo "No records found"', "    exit 2", "else",
             '    echo "$count records found"', "fi"]
        v = rng.choice(vals)
        inv = [(f"{F} {v}", "ok"), (f"{F} {absent}", "none"), (f"missing.tsv {v}", "missing"),
               (f"{F}", "usage"), (f"{F} {v} extra", "usage")]
        return Script(name, lines, ds, inv), kind

    name = rng.choice(["loop_count.sh", "check_values.sh"])
    lst = rng.sample(vals, min(2, len(vals))) + [absent]
    rng.shuffle(lst)
    lines = ["#!/bin/bash", ""] + \
        _ifblock('[ ! -r "$1" ]', ['echo "Cannot read $1"', "exit 1"]) + \
        ["", f"for v in {' '.join(lst)}", "do", '    n=$(grep -cw "$v" "$1")',
         "    if [ $n -gt 1 ]", "    then", '        echo "$v: $n (repeated)"', "    else",
         '        echo "$v: $n"', "    fi", "done"]
    inv = [(F, "ok"), ("missing.tsv", "missing")]
    return Script(name, lines, ds, inv), kind


CASE_NOTE = {
    "usage": "Il numero di argomenti ($#) non è quello atteso: stampa l'usage ed esce con status 1.",
    "missing": "Il file non esiste/non è leggibile: [ ! -r ... ] è vero → messaggio ed exit 1.",
    "notfound": "grep -qw non trova il valore → exit status ≠ 0 → ramo else: exit 2.",
    "none": "Nessun record soddisfa la condizione → ramo con 0 record.",
    "swapped": "Argomenti invertiti: $1 è il file e $2 il valore → grep cerca il nome del file dentro un file "
               "che non esiste (errore di grep su stderr, status 2) → ramo else.",
    "ok": "Il controllo iniziale passa e il comando principale trova dei record; exit status 0.",
}


class ScriptRunQ(Question):
    def __init__(self, script, args, case):
        self.script, self.args, self.case = script, args, case

    def ask(self):
        print(col("  Cosa stampa questa invocazione, e con quale exit status termina?", "B"))
        print(col(f"      $ ./{self.script.name} {self.args}", "c", "B"))
        out, st, _ = self.script.execute(self.args)
        ans = ask_block()
        if ans is None:
            ok = False
        else:
            s = ask_line("  exit status > ").strip()
            ok = norm_lines(ans) == norm_lines(out) and s == str(st)
        verdict(ok)
        print(col("  Output corretto:", "y"))
        print(indent(out))
        print(col(f"  Exit status: {st}", "y"))
        print(col("  " + CASE_NOTE.get(self.case, ""), "d"))
        return ok


class ScriptFileQ(Question):
    def __init__(self, script, args):
        self.script, self.args = script, args

    def ask(self):
        print(col(f"  Dopo questa invocazione, cosa contiene {self.script.outfile}?", "B"))
        print(col(f"      $ ./{self.script.name} {self.args}", "c", "B"))
        _, _, content = self.script.execute(self.args)
        ans = ask_block()
        ok = verdict(ans is not None and norm_lines(ans) == norm_lines(content or ""))
        print(col("  Contenuto corretto:", "y"))
        print(indent(content or ""))
        print(col("  awk con print a, b, c separa con spazi (OFS di default), non con TAB.", "d"))
        return ok


class ScriptVarsQ(Question):
    def __init__(self, script, args):
        self.script, self.args = script, args

    def ask(self):
        a = self.args.split()
        vals = {"$0": f"./{self.script.name}", "$#": str(len(a))}
        for i, x in enumerate(a, 1):
            vals[f"${i}"] = x
        names = ["$0"] + [f"${i}" for i in range(1, len(a) + 1)] + ["$#"]
        print(col("  Per l'invocazione seguente, dai i valori di " + ", ".join(names) +
                  " (separati da spazio, in quest'ordine):", "B"))
        print(col(f"      $ ./{self.script.name} {self.args}", "c", "B"))
        print(col("  (? = mostra soluzione, q = esci)", "d"))
        ans = ask_line().split()
        exp = [vals[n] for n in names]
        ok = verdict(ans == exp)
        print(col("  Risposta: ", "y") + ", ".join(f"{n}={vals[n]}" for n in names))
        return ok


def script_questions(rng, ds):
    script, kind = make_script(rng, ds)
    inv = list(script.invocations)
    first = inv[0]
    qs = []
    if kind == "select":
        qs.append(rng.choice([ScriptVarsQ(script, first[0]), ScriptRunQ(script, *first)]))
        qs.append(ScriptFileQ(script, first[0]))
        qs.append(ScriptRunQ(script, *rng.choice(inv[1:])))
    else:
        rest = inv[1:]
        rng.shuffle(rest)
        qs = [ScriptRunQ(script, *first)] + [ScriptRunQ(script, *x) for x in rest[:2]]
        if len(qs) < 3:
            qs.append(ScriptVarsQ(script, first[0]))
    return script, qs


# ---------------------------------------------------------------- Quiz teorico (dalle slide)

QUIZ = [
    ("Cosa fa `cd -`?", "Torna alla directory di lavoro precedente",
     ["Torna alla home", "Va alla directory padre", "Dà errore"]),
    ("Quale comando mostra la documentazione di un built-in come cd?", "help cd",
     ["man cd", "which cd", "cd --help"]),
    ("Cosa succede con `rmdir results` se results contiene file?",
     "Fallisce: rmdir rimuove solo directory vuote",
     ["Rimuove la directory e il contenuto", "Chiede conferma", "Sposta il contenuto nella directory padre"]),
    ("`touch notes.txt` su un file già esistente:", "Aggiorna la data di modifica senza cambiare il contenuto",
     ["Svuota il file", "Dà errore", "Crea notes.txt.1"]),
    ("Chi espande il glob in `ls *.fastq`?", "La shell (Bash), prima di eseguire il comando",
     ["Il comando ls", "Il kernel", "Nessuno: ls riceve la stringa *.fastq"]),
    ("Se un glob non corrisponde a nessun file, Bash di norma:", "Passa il pattern invariato al comando",
     ["Passa una lista vuota", "Si ferma con un errore", "Crea un file con quel nome"]),
    ("Cosa stampa `echo \"*.fastq\"`?", "*.fastq (le virgolette impediscono l'espansione)",
     ["I nomi dei file .fastq", "Niente", "Un errore"]),
    ("Differenza fra brace expansion `{1..3}` e glob:", "Le graffe generano stringhe anche per file inesistenti",
     ["Le graffe corrispondono solo a file esistenti", "Sono identiche", "Le graffe funzionano solo con echo"]),
    ("Su una directory, quali permessi servono per creare o rimuovere file al suo interno?", "w e x",
     ["solo w", "r e w", "r e x"]),
    ("Su una directory, quali permessi servono per listarla ed entrarci?", "r e x",
     ["solo r", "solo x", "w e x"]),
    ("Primo carattere `l` in `ls -l`:", "Link simbolico", ["Libreria", "File bloccato (locked)", "File lungo"]),
    ("Cosa succede a un link simbolico se il suo target viene cancellato?",
     "Rimane ma diventa 'rotto' (broken)",
     ["Viene cancellato anch'esso", "Diventa una copia del file", "Punta automaticamente alla home"]),
    ("Cosa fa `chmod go-rwx private.txt`?", "Toglie tutti i permessi a gruppo e altri",
     ["Toglie tutti i permessi al proprietario", "Dà tutti i permessi a gruppo e altri", "Rende il file nascosto"]),
    ("Perché si scrive `./analysis.sh` e non `analysis.sh`?",
     "Perché la directory corrente (.) di norma non è nel PATH",
     ["Perché lo script non è eseguibile", "Perché .sh è obbligatorio", "Per eseguirlo come root"]),
    ("Differenza fra `type echo` e `which echo`?",
     "type dice cosa esegue Bash (builtin), which cerca un eseguibile nel PATH",
     ["Sono equivalenti", "which mostra sempre cosa esegue Bash", "type funziona solo con alias"]),
    ("`export PATH=$PATH:.` vale:", "Solo per la sessione di shell corrente",
     ["Per sempre", "Per tutti gli utenti", "Solo per il prossimo comando"]),
    ("Quale comando elenca il contenuto di project.tar.gz senza estrarlo?", "tar -tzf project.tar.gz",
     ["tar -czf project.tar.gz", "tar -xzf project.tar.gz", "gunzip -l project.tar.gz"]),
    ("Dopo `gzip reads.fastq` nella directory c'è:", "Solo reads.fastq.gz (l'originale è sostituito)",
     ["reads.fastq e reads.fastq.gz", "reads.tar.gz", "Una directory reads/"]),
    ("Come si legge un file .gz senza decomprimerlo?", "zless file.gz", ["less -z file.gz", "cat file.gz", "tar -x file.gz"]),
    ("`scp alice@host:~/project/results.tsv .`:", "Copia il file remoto nella directory locale corrente",
     ["Copia il file locale sul server", "Apre una shell remota", "Sposta il file sul server"]),
    ("`uniq` rimuove le righe duplicate:", "Solo se sono consecutive", ["Ovunque nel file", "Solo se il file è un TSV", "Solo con -d"]),
    ("`sort` senza opzioni ordina 9, 10, 100 come:", "10, 100, 9 (ordine lessicografico)",
     ["9, 10, 100", "100, 10, 9", "Dà errore sui numeri"]),
    ("Differenza fra `>` e `>>`:", "> sovrascrive il file, >> aggiunge in fondo",
     ["> aggiunge, >> sovrascrive", "Sono identici", ">> redirige lo stderr"]),
    ("Cosa fa `2>&1`?", "Manda lo stderr dove va in quel momento lo stdout",
     ["Manda lo stdout nello stderr", "Scarta gli errori", "Scrive nel file 1"]),
    ("Lo standard error passa attraverso una pipe `|`?", "No, di default passa solo lo stdout",
     ["Sì, sempre", "Solo se il comando fallisce", "Solo con grep"]),
    ("In `cmd1 || cmd2`, cmd2 viene eseguito:", "Solo se cmd1 fallisce",
     ["Solo se cmd1 ha successo", "Sempre", "Prima di cmd1"]),
    ("Differenza fra `wc -l < file` e `wc -l file`:",
     "Il primo stampa solo il numero, il secondo anche il nome del file",
     ["Nessuna", "Il primo conta i caratteri", "Il secondo legge dallo stdin"]),
    ("A cosa serve /dev/null?", "Scarta tutto ciò che vi viene scritto",
     ["È un file di log", "Contiene gli errori", "È la directory dei dispositivi vuoti"]),
    ("`sed -n '/GAT/'` senza il comando p stampa:", "Nulla (nessun comando)",
     ["Le righe con GAT", "Tutte le righe", "Un errore di sintassi sempre"]),
    ("`sed 'p' file` (senza -n) stampa:", "Ogni riga due volte", ["Ogni riga una volta", "Nulla", "Solo l'ultima riga"]),
    ("`sed 's/AAA/ACG/'` su AAAAAA (senza g) produce:", "ACGAAA", ["ACGACG", "AAAAAA", "ACGACGACG"]),
    ("`sed -i 's/A/T/g' f.txt`:", "Modifica direttamente f.txt (in-place)",
     ["Stampa il risultato senza toccare f.txt", "Ignora maiuscole", "Crea f.txt.bak"]),
    ("`sed 'y/ACGT/TGCA/'` applicato a una sequenza calcola:", "Il complemento (non il reverse complement)",
     ["Il reverse complement", "La sequenza al contrario", "Le occorrenze di ACGT"]),
    ("Nelle regex, `.` significa:", "Un qualsiasi carattere", ["Un punto letterale", "Zero o più caratteri", "La fine della riga"]),
    ("Nelle regex, `*` significa:", "Zero o più copie dell'elemento precedente",
     ["Qualsiasi sequenza di caratteri", "Una o più copie", "Un carattere qualsiasi"]),
    ("La regex `^[0-255]$` corrisponde a:", "Solo 0, 1, 2 o 5",
     ["Gli interi da 0 a 255", "Qualsiasi numero", "Solo 0 e 255"]),
    ("`grep -v`:", "Seleziona le righe che NON corrispondono", ["Mostra la versione", "Output verboso", "Conta le righe"]),
    ("`grep -w treated`:", "Trova treated solo come parola intera", ["Ignora le maiuscole", "Conta le righe", "Cerca in tutte le directory"]),
    ("`grep -c pat file` stampa:", "Il numero di righe che corrispondono", ["Le righe con i colori", "Il numero di caratteri", "I numeri di riga"]),
    ("In awk, NR e NF sono:", "Numero del record corrente e numero di campi del record",
     ["Numero di righe totali e numero di file", "Nome del record e nome del file", "Separatori di input e output"]),
    ("In awk una variabile numerica non inizializzata vale:", "0", ["Errore", "-1", "La stringa \"null\""]),
    ("In awk, `print $1, $2` separa i campi con:", "Uno spazio (OFS di default)", ["Un TAB", "Niente", "Una virgola"]),
    ("Quando viene eseguito il blocco BEGIN di awk?", "Una volta, prima di leggere il primo record",
     ["Per ogni riga", "Alla fine", "Solo se il file è vuoto"]),
    ("In Bash, `name = value` (con spazi):", "È un errore: non sono ammessi spazi attorno a =",
     ["Assegna value a name", "Confronta name e value", "Esporta la variabile"]),
    ("In uno script, `$#` contiene:", "Il numero di argomenti", ["Il nome dello script", "L'exit status", "Tutti gli argomenti"]),
    ("In uno script, `$0` contiene:", "Il nome con cui è stato invocato lo script",
     ["Il primo argomento", "Il numero di argomenti", "Sempre 0"]),
    ("`$?` contiene:", "L'exit status dell'ultimo comando", ["Il PID", "Il numero di argomenti", "L'ultimo argomento"]),
    ("Un exit status 0 significa:", "Successo", ["Errore", "Nessun output", "File vuoto"]),
    ("`[ -r \"$f\" ]` è vero se:", "Il percorso è leggibile", ["È una directory", "È un file regolare vuoto", "È un link"]),
    ("`if grep -q X file` decide il ramo in base a:", "L'exit status di grep",
     ["Il testo stampato da grep", "Il numero di righe del file", "La variabile $X"]),
    ("A cosa serve la prima riga `#!/bin/bash`?", "Indica l'interprete per l'esecuzione diretta",
     ["È un commento qualsiasi", "Rende lo script eseguibile", "Importa le funzioni di Bash"]),
    ("`records=$(wc -l < f)`:", "Salva l'output di wc nella variabile (newline finale rimossa)",
     ["Salva la stringa 'wc -l < f'", "Esegue wc in background", "Salva l'exit status"]),
    ("Nel prompt, `#` al posto di `$` indica:", "L'utente root (amministratore)", ["Un commento", "Una shell remota", "Un errore"]),
    ("`comm -1 -2 a b` (file ordinati) stampa:", "Solo le righe presenti in entrambi i file",
     ["Le righe solo in a", "Le righe solo in b", "Tutte le righe"]),
    ("In `diff -u`, le righe che iniziano con `-`:", "Sono solo nel primo file", ["Sono solo nel secondo", "Sono uguali", "Sono commenti"]),
    ("Il delimitatore di default di `cut -f`:", "Il TAB", ["Lo spazio", "La virgola", "Qualsiasi spazio bianco"]),
    ("`tail -n +3 file`:", "Stampa dalla riga 3 fino alla fine", ["Stampa le ultime 3 righe", "Salta le ultime 3", "Stampa la riga 3"]),
    ("`echo ACG | wc -c` stampa:", "4 (conta anche il newline)", ["3", "1", "0"]),
    ("`awk -v n=10 '$1 >= n'`: a cosa serve -v?", "Passa un valore della shell come variabile awk",
     ["Inverte la selezione", "Output verboso", "Legge il programma da file"]),
    ("Quale comando cerca in file compressi con gzip?", "zgrep", ["grep -z", "gzip -grep", "zless -g"]),
]


def q_quiz(rng, _ds=None):
    t, r, w = rng.choice(QUIZ)
    return MCQ(t, r, w, rng=rng)


# ---------------------------------------------------------------- sessioni

def practice(name, make, use_ds=True):
    rng = random.Random()
    good = tot = 0
    print(col(f"\n=== {name} ===  (q per tornare al menu)", "m", "B"))
    try:
        while True:
            ds = random_dataset(rng) if use_ds else None
            q = make(rng, ds) if use_ds else make(rng)
            print(col(f"\n--- Domanda {tot + 1} ---", "b", "B"))
            if use_ds and isinstance(q, OutputQ) and q.ds:
                ds.show()
                print()
            tot += 1
            good += bool(q.ask())
            print(col(f"  Punteggio: {good}/{tot}", "d"))
    except Quit:
        pass
    print(col(f"\nRisultato: {good} corrette su {tot}.", "B"))


def practice_script():
    rng = random.Random()
    good = tot = 0
    print(col("\n=== Esercizio 4: analisi di script ===  (q per tornare al menu)", "m", "B"))
    try:
        while True:
            ds = random_dataset(rng)
            script, qs = script_questions(rng, ds)
            ds.show()
            script.show()
            for q in qs:
                print(col(f"\n--- Domanda {tot + 1} ---", "b", "B"))
                tot += 1
                good += bool(q.ask())
            print(col(f"  Punteggio: {good}/{tot}", "d"))
            ask_line(col("\n  Invio per un nuovo script, q per il menu ", "d"))
    except Quit:
        pass
    print(col(f"\nRisultato: {good} corrette su {tot}.", "B"))


def exam():
    rng = random.Random()
    ds = random_dataset(rng)
    print(col("\n================ SIMULAZIONE D'ESAME ================", "m", "B"))
    print(col("  Computational Tools and Scripting — 4 esercizi, 32 punti", "m"))
    ds.show()
    ex1 = [rng.choice([q_path, q_cd])(rng), rng.choice([q_glob, q_glob, q_brace])(rng),
           rng.choice([q_perm, q_perm, q_chmod, q_prompt, q_type])(rng)]
    ex2 = []
    cmds = ex2_templates(rng, ds)
    while len(ex2) < 3:
        cmd = _pick_cmd(rng, ds, cmds)
        cmds.remove(cmd)
        ex2.append(OutputQ(ds, cmd))
    ex3 = [q_grep(rng, ds), q_sed(rng, ds), q_awk(rng, ds)]
    script, ex4 = script_questions(rng, ds)
    parts = [("Esercizio 1 — file system, glob, permessi", 7, ex1),
             ("Esercizio 2 — scrivi l'output esatto", 7, ex2),
             ("Esercizio 3 — scrivi l'output esatto (grep, sed, awk)", 9, ex3),
             ("Esercizio 4 — script", 9, ex4)]
    score = 0.0
    results = []
    try:
        for title, pts, qs in parts:
            print(col(f"\n\n##### {title}  [{pts} punti] #####", "m", "B"))
            if qs is ex4:
                script.show()
            elif qs is not ex1:
                ds.show()
            got = 0
            for i, q in enumerate(qs):
                print(col(f"\n  {'abc'[i]}.", "b", "B"))
                got += bool(q.ask())
            results.append((title, got, len(qs), pts * got / len(qs), pts))
            score += pts * got / len(qs)
    except Quit:
        print(col("\n  Simulazione interrotta.", "y"))
    print(col("\n================ RISULTATO ================", "m", "B"))
    for title, got, n, p, pts in results:
        print(f"  {title:55s} {got}/{n}   {p:4.1f}/{pts}")
    print(col(f"  Totale: {score:.1f} / 32", "B"))


MENU = [
    ("Simulazione d'esame completa (4 esercizi, 32 punti)", exam),
    ("Esercizio 1 — percorsi, cd, glob, brace, permessi, chmod, prompt",
     lambda: practice("Esercizio 1", lambda rng: rng.choice(EX1)(rng), use_ds=False)),
    ("Esercizio 2 — cut, sort, uniq, head, tail, wc", lambda: practice("Esercizio 2", q_ex2)),
    ("Esercizio 3 — grep, sed, awk (misti)", lambda: practice("Esercizio 3", q_ex3)),
    ("   solo grep", lambda: practice("grep", q_grep)),
    ("   solo sed", lambda: practice("sed", q_sed)),
    ("   solo awk", lambda: practice("awk", q_awk)),
    ("Esercizio 4 — analisi di script (argomenti, if, exit status, for)", practice_script),
    ("Redirezioni, pipe, ; && || ed exit status", lambda: practice("Redirezioni e liste di comandi", q_redir)),
    ("Quiz di teoria (domande a scelta multipla dalle slide)", lambda: practice("Quiz di teoria", q_quiz)),
]


def main():
    while True:
        print(col("\n╔══════════════════════════════════════════════════╗", "c"))
        print(col("║   Allenamento Bash — Computational Tools & Scripting   ║", "c", "B"))
        print(col("╚══════════════════════════════════════════════════╝", "c"))
        for i, (t, _) in enumerate(MENU, 1):
            print(f"  {i:2d}) {t}")
        print("   0) Esci")
        try:
            s = input("\n  scelta > ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if s == "0" or s.lower() == "q":
            return
        if s.isdigit() and 1 <= int(s) <= len(MENU):
            try:
                MENU[int(s) - 1][1]()
            except KeyboardInterrupt:
                print(col("\n  (interrotto)", "d"))


if __name__ == "__main__":
    main()
