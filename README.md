# opsh : mini-shell en Python

Projet semestriel de **Systèmes d'Exploitation** (UIR / ESIN), Projet 2.

`opsh` est un interpréteur de commandes écrit en Python. Il lit une commande, la découpe, puis la lance dans un **processus fils** (`fork` / `exec` / `wait`), comme le fait Bash. Les commandes classiques de Linux y sont **renommées** (par exemple `cd` devient `go`), et le pipe `|` s'écrit `->`.

Fonctionnalités : commandes intégrées et alias, pipes `->`, exécution en arrière-plan (`&`), gestion des signaux `SIGINT` et `SIGCHLD`, substitution de commande `$(...)`, fichier de configuration `.opshrc`, historique avec les flèches et complétion avec la touche Tab.

## Équipe

| Membre | Partie principale |
|---|---|
| Fatouma AMADOU YACOUBA CISSE | Noyau du shell : boucle, builtins, alias, pipes, signaux, jalon 5 |
| Saran OULARE BANTOUN |  Variables et expansion (`$VAR`, `export`, `$?`, `$!`) |
| Jennat SRII | Redirections `>`, `>>`, `<` |


## Prérequis

- **Linux** (Ubuntu recommandé) ou **WSL2** sous Windows.
- **Python 3.8 ou plus récent** (`python3 --version`).

> **Attention : opsh ne fonctionne pas sous Windows natif** (PowerShell, Git Bash, bouton « Run » de VS Code Windows). Il utilise `os.fork()`, qui n'existe que sous Linux et macOS. Sous Windows, il faut lancer le programme dans un terminal **Ubuntu (WSL)**.

### Installer WSL (Windows)

1. Dans PowerShell (administrateur) : `wsl --install`, puis redémarrer.
2. Ouvrir l'application **Ubuntu** et créer un nom d'utilisateur et un mot de passe.
3. Dans VS Code, installer l'extension **WSL** (Microsoft), puis ouvrir le dossier du projet avec « Connect to WSL ».

## Installation et lancement

Dans un terminal Ubuntu :

```bash
git clone https://github.com/f-cisse/project.fjs.git
cd project.fjs
python3 code/pg_sys.py
```

Un message de bienvenue s'affiche, puis le prompt, qui indique le dossier courant :

```text
opsh:~/project.fjs>
```

Pour quitter, tapez `quit` (ou Ctrl+D).

Aucune bibliothèque externe n'est nécessaire : seuls des modules standard de Python sont utilisés (`os`, `sys`, `shlex`, `signal`, `readline`, `atexit`, `re`).

## Commandes disponibles

### Commandes intégrées (builtins)

Ce sont des fonctions que le shell exécute **lui-même**.

| Commande opsh | Équivalent Bash | Rôle |
|---|---|---|
| `go [dossier]` | `cd` | change de dossier (sans argument : dossier personnel) |
| `quit` | `exit` | quitte le shell |
| `path` | `pwd` | affiche le dossier courant |
| `say texte` | `echo` | affiche le texte |
| `info` | `help` | affiche l'aide |
| `past` | `history` | affiche l'historique des commandes de la session |
| `osinfo` | (spécifique au TP) | affiche `Systèmes d'Exploitation -- UIR/ESIN` |

### Alias (commandes Linux renommées)

Ce sont des **noms de remplacement** : opsh traduit l'alias en vraie commande, puis la lance avec `fork` + `exec`. Les options passent telles quelles (par exemple `del -r dossier` pour supprimer un dossier).

| Commande opsh | Équivalent Bash | Rôle |
|---|---|---|
| `list` | `ls` | liste les fichiers et dossiers |
| `show` | `cat` | affiche le contenu d'un fichier |
| `copy` | `cp` | copie un fichier |
| `move` | `mv` | déplace ou renomme |
| `del` | `rm` | supprime |
| `newdir` | `mkdir` | crée un *dossier* |
| `newfile` | `touch` | crée un *fichier* vide |


### Opérateurs

| Opérateur | Rôle | Exemple |
|---|---|---|
| `->` | **pipe** : la sortie de la commande de gauche devient l'entrée de celle de droite | `list -> wc -l` |
| `&` (en fin de ligne) | lance la commande en **arrière-plan** : le prompt revient tout de suite | `sleep 10 &` |
| `$(cmd)` ou `` `cmd` `` | **substitution** : remplacée par ce que `cmd` affiche | `say Dossier : $(path)` |

On peut chaîner plusieurs commandes : `a -> b -> c`. Les redirections `>`, `>>` et `<` sont décrites dans le tableau d'avancement.

## Exemple de session

```text
opsh:~/project.fjs> osinfo
Systèmes d'Exploitation -- UIR/ESIN
opsh:~/project.fjs> newdir essai
opsh:~/project.fjs> go essai
opsh:~/project.fjs/essai> newfile a.txt
opsh:~/project.fjs/essai> list -> wc -l
1
opsh:~/project.fjs/essai> say Mots : $(osinfo -> wc -w)
Mots : 4
opsh:~/project.fjs/essai> sleep 10 &
[arrière-plan] 4321
opsh:~/project.fjs/essai> go ..
opsh:~/project.fjs> foo
opsh: commande introuvable : foo
opsh:~/project.fjs> quit
```

## Fonctionnalités détaillées

### Arrière-plan (`&`) et signaux

- Avec `&`, le shell **n'attend pas** le fils : il affiche son PID et rend le prompt.
- **`SIGINT`** (Ctrl+C) : le shell l'ignore (il ne meurt pas). Un fils au premier plan le reçoit normalement et s'arrête. Un fils d'arrière-plan l'ignore.
- **`SIGCHLD`** : le système l'envoie au shell chaque fois qu'un fils se termine. Le gestionnaire `sigchld` récupère alors les fils terminés avec `os.waitpid(-1, os.WNOHANG)`, ce qui évite les **zombies**.

### Substitution de commande

`$(cmd)` ou `` `cmd` `` est remplacé par la sortie de `cmd` **avant** le découpage de la ligne. Le shell exécute `cmd` dans un fils dont la sortie est branchée sur un tube, puis lit le tube. Les substitutions imbriquées (`$(say $(osinfo))`) sont gérées.

### Fichier `.opshrc`

Au démarrage, opsh lit `~/.opshrc` s'il existe. Chaque ligne est exécutée comme si on l'avait tapée. Les lignes vides et celles qui commencent par `#` sont ignorées.

```text
# exemple de ~/.opshrc
say Bienvenue dans opsh
```

### Historique et complétion

- **Flèches haut et bas** : rappellent les commandes précédentes. L'historique est sauvegardé dans `~/.opsh_history` et retrouvé au prochain lancement.
- **Touche Tab** : complète le nom d'une commande en début de ligne (ou après `->`), et les noms de fichiers et de dossiers ailleurs.
- `past` affiche les commandes tapées pendant la session en cours.

## Comment ça fonctionne

### Toutes les fonctions du code

| Fonction | Rôle |
|---|---|
| `chemins()` | Construit le **prompt** : `opsh:<dossier courant>> `. Remplace le dossier personnel par `~`. |
| `builtin(args, historique)` | Exécute les builtins qui affichent un résultat : `path`, `say`, `osinfo`, `info`, `past`. |
| `pipeline_fork(commandes, historique, arriere_plan=False)` | **Cœur du shell** : pour chaque commande, remplace l'alias, traite `go` et `quit`, crée les tubes, fait le `fork`, branche les entrées/sorties (`dup2`), lance la commande (`execvp`), puis attend les fils ou les laisse en arrière-plan. |
| `sigchld(num_signal, frame)` | Gestionnaire du signal `SIGCHLD` : récupère les fils terminés, sans bloquer (`WNOHANG`), pour éviter les zombies. |
| `capturer_sortie(commande, historique)` | Exécute une commande dans un fils et **renvoie ce qu'elle a affiché** (lecture du tube par le père). Sert à la substitution. |
| `substituer(ligne, historique)` | Repère les `$(...)` et les backticks dans la ligne et les remplace par la sortie de la commande (les plus internes d'abord). |
| `traiter_ligne(entree, historique)` | Traite une ligne complète : substitution, détection du `&`, découpage sur `->`, appel de `pipeline_fork`. Utilisée par la boucle et par `.opshrc`. |
| `charger_rc(historique)` | Lit `~/.opshrc` et exécute chaque ligne au démarrage. |
| `completer(texte, etat)` | Fonction appelée par `readline` quand on appuie sur Tab : renvoie les propositions de complétion. |
| `configurer_readline()` | Active la complétion, charge l'historique sauvegardé et prévoit son enregistrement à la sortie (`atexit`). |
| `repl()` | **R**ead-**E**val-**P**rint **L**oop : installe les gestionnaires de signaux, charge `.opshrc`, puis lit les lignes et les passe à `traiter_ligne`. Gère Ctrl+D (sortie) et Ctrl+C. |

### Variables globales

| Variable | Rôle |
|---|---|
| `ALIASES` | Dictionnaire alias vers vraie commande (`'list': 'ls'`...). |
| `builtin_affichage` | Liste des builtins exécutés dans le fils (`path`, `say`, `info`, `past`, `osinfo`). |
| `pids_arriere_plan` | Ensemble des PIDs lancés avec `&`. |
| `FICHIER_RC` | Chemin de `~/.opshrc`. |
| `FICHIER_HIST` | Chemin de `~/.opsh_history`. |
| `COMMANDES` | Liste des noms de commandes proposés par la complétion. |

### Déroulement d'une ligne

Pour `list -> wc -l` :

1. `repl()` lit la ligne et appelle `traiter_ligne`.
2. `substituer` remplace les éventuels `$(...)`, puis on retire le `&` final s'il y en a un.
3. La ligne est découpée sur `->` : deux commandes, `list` et `wc -l`.
4. Pour chaque commande, `pipeline_fork` la découpe en mots avec `shlex.split` (qui gère les guillemets) et remplace l'alias (`list` devient `ls`).
5. `go` et `quit` sont exécutés **par le shell lui-même**, avant tout `fork`.
6. Un **tube** (`os.pipe()`) est créé entre chaque paire de commandes.
7. `os.fork()` crée un **processus fils** par commande.
8. Dans chaque fils : `os.dup2` branche l'entrée et la sortie sur les tubes, puis le fils exécute un builtin d'affichage, ou `os.execvp` qui **remplace** le fils par le programme demandé.
9. Le père ferme ses copies des tubes et attend ses fils avec `os.waitpid` (sauf en arrière-plan).


### PID et PPID

Chaque processus possède un **PID** (son identifiant) et un **PPID** (le PID de son père). Dans l'exemple ci-dessus, les deux fils ont pour PPID le PID du shell. On peut le vérifier dans opsh :

```text
opsh:~> ps -f
```

### Gestion des erreurs

| Situation | Comportement |
|---|---|
| Commande inconnue | message sur **stderr** et code de sortie **127** (convention de Bash) |
| Dossier inexistant avec `go` | message d'erreur, le shell continue |
| Guillemet non fermé | message d'erreur, le shell continue |
| Ligne vide | ignorée |
| Ctrl+C | ignoré par le shell, qui affiche une nouvelle ligne |
| Ctrl+D | sortie propre |

## État d'avancement

| Jalon | Contenu | État |
|---|---|---|
| 1 | Boucle REPL, découpage sur `->`, `fork` / `exec` / `wait` | Fait |
| 2 | Builtins et alias | Fait |
| 2 | Redirections `>`, `>>`, `<` | [À compléter] |
| 3 | Pipes `->`, arrière-plan `&`, signaux `SIGINT` / `SIGCHLD` | Fait |
| 4 | Variables et expansion (`$VAR`, `export`, `$?`, `$!`) | [À compléter] |
| 5 | Substitution `$(...)`, `.opshrc`, historique et complétion | Fait |
| 6 | Mode script (`if` / `for` / `while`) | [À compléter] |

## Concepts du cours illustrés

- **Programme vs processus**, et `fork` / `exec` / `wait`.
- **Zombie** (fils terminé non récupéré) et **orphelin** (fils dont le père est mort). `waitpid` et le gestionnaire `SIGCHLD` évitent les zombies.
- **Descripteurs de fichiers** 0 (stdin), 1 (stdout), 2 (stderr), et `dup2`.
- **Tube** (`pipe`) comme moyen de communication entre processus (IPC), utilisé pour `->` et pour `$(...)`.
- **Signaux** : `SIGINT` (clavier), `SIGCHLD` (fin d'un fils), et le fait qu'un signal ignoré le reste après `exec`.
- **`go` builtin** : pourquoi un changement de dossier ne peut pas se faire dans un fils.
- **Mode utilisateur / noyau** : `fork`, `execvp`, `pipe`, `dup2`, `waitpid` sont des appels système.
- **`PATH`** : `os.execvp` cherche le programme dans les dossiers du `PATH`.

## Limites connues

- Fonctionne uniquement sous Linux / WSL.
- `past` n'affiche que les commandes de la session en cours (les flèches, elles, utilisent l'historique sauvegardé).
- La substitution `$(...)` ne tient pas compte des apostrophes simples : `say '$(path)'` est quand même substitué.
- Le gestionnaire `sigchld` utilise `waitpid(-1, ...)` : il peut récupérer un fils du premier plan avant le père, qui perd alors son code de retour (à prendre en compte pour `$?`).
- `go -` (retour au dossier précédent) n'est pas géré, et `go` / `quit` ne peuvent pas faire partie d'un pipe.

## Structure du dépôt

```text
project.fjs/
├── code/
│   └── pg_sys.py      # le shell opsh
├── README.md          # ce fichier
├── report.pdf         # rapport 
└── demo.mp4           # vidéo de démonstration
```

## Livrables du projet

`code/` · `README.md` · `report.pdf` · `demo.mp4` (vidéo).