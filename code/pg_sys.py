""" Les processus (fork()) """
# permet de cree un processus fils a partir d'un processus pere, 
# le processus fils est une copie du processus pere, il herite de son environnement et de ses variables. 

""" il nous faut importer la blibliopteque  'os' , celle ci permet 
de gere les signaux , les processus, acceder au systeme de  fichiers, gere les groupe et les utilisateurs"""

"""Le module sys est un module natif de Python qui permet d'interagir
 directement avec l'interpréteur et l'environnement d'exécution """

""" Le module natif shlex  permet de découper et sécuriser des 
chaînes de caractères comme le ferait un terminal Unix"""

"""Le module subprocess permet de lancer de nouveaux processus, les connecter à des tubes
 d'entrée/sortie/erreur, et d'obtenir leurs codes de retour. """

""" le module signal permetde gérer les signaux système  """
"""Le module readline permet Permet de sauvegarder et de parcourir les commandes saisies précédemment  """
"""Le module standard atexit permet d'exécuter automatiquement des fonctions au moment où un programme Python se termine. """
""" Le module standard re (pour Regular Expressions) permet de manipuler, rechercher et valider du texte à l'aide d'expressions régulières."""

import sys
import os
import shlex
import signal
import readline
import atexit
import re

# rappel: pid = id du processus, et ppid = parent du pid précédent

"""_____________________________________________________________________________________________________________________"""
print("Bienvenue dans le shell opsh ! Tapez 'info' pour la liste des commandes disponibles.")
ALIASES = {  # commande opsh demander dans lennoncé du projet et leur equivalent 
    'list': 'ls',
    'show': 'cat',
    'copy': 'cp',
    'move': 'mv',
    'del': 'rm',
    'newdir': 'mkdir',
    'newfile': 'touch',
}

builtin_affichage= ["path", "say", "info", "past", "osinfo"]  # liste des builtins demandés dans l'énoncé du projet

def builtin(args, historique):
    """Exécute les builtins qui produisent un affichage."""
    if args[0] == "path": # path remplace pwd
        print(os.getcwd())
    elif args[0] == "say": # say remplace echo
        print(" ".join(args[1:]))

    elif args[0] == "osinfo":  #osinfo spécifique au TP
        print("Systèmes d'Exploitation -- UIR/ESIN")
    elif args[0] == "info":
         print("""
=== opsh : aide ===

~~~Commandes intégrées :

  go [dossier]   change de dossier (sans argument : dossier personnel)     (cd)
  path               affiche le dossier courant                            (pwd)
  say texte        affiche le texte                                        (echo)
  past                affiche l'historique des commandes                   (history)
  info                affiche cette aide                                   (help)
  osinfo             affiche le nom du cours   
  quit                 quitte le shell                                      (exit)


~~~Alias (commandes Linux renommées) :

  list                     liste les fichiers et dossiers   (ls)
  show fichier      affiche le contenu d'un fichier         (cat)
  copy src dest     copie un fichier                        (cp)
  move src dest    déplace ou renomme un fichier            (mv)
  del fichier          supprime un fichier                  (rm)
  newdir nom       crée un dossier                          (mkdir)
  newfile nom      crée un fichier vide                     (touch)


~~~Opérateurs :

  cmd1 -> cmd2     envoie la sortie de cmd1 à cmd2 (pipe)
  cmd > fichier       écrit la sortie dans un fichier (écrase)
  cmd >> fichier     ajoute la sortie à la fin d'un fichier
  cmd < fichier        lit l'entrée depuis un fichier
  cmd &                  lance la commande en arrière-plan
""")
         
    elif args[0] == "past":
        for i, cmd in enumerate(historique, 1):
            print(f" {i}  {cmd}")





"""____________________________________________________________________________________________________________________________"""
def chemins():
    chemin = os.getcwd()               # dossier courant
    home = os.path.expanduser("~")     # dossier personnel
    if chemin == home or chemin.startswith(home + "/"):
        chemin = "~" + chemin[len(home):]   # remplace /home/fcisse par ~
    return f"opsh:{chemin}> "


def extraire_redirections(args):
    """Sépare les mots de la commande et les redirections (> >> <).
    Renvoie (args_propres, fichier_entree, fichier_sortie, ajout)."""
    propres = []
    entree = None
    sortie = None
    ajout = False
    i = 0
    while i < len(args):
        if args[i] == ">" and i + 1 < len(args):
            sortie = args[i + 1]
            ajout = False
            i += 2
        elif args[i] == ">>" and i + 1 < len(args):
            sortie = args[i + 1]
            ajout = True
            i += 2
        elif args[i] == "<" and i + 1 < len(args):
            entree = args[i + 1]
            i += 2
        else:
            propres.append(args[i])
            i += 1
    return propres, entree, sortie, ajout


pids_arriere_plan = set()   # processus lancés avec "&" et pas encore terminés

def pipeline_fork(commandes,historique, local_vars, last_status, last_bg_pid, arriere_plan= False):
    nb_cmds = len(commandes)  
    pids = []
    input_file = 0  # Entrée standard initiale (stdin = 0)

    for i, cmd in enumerate(commandes):
        # Découpage sécurisé des arguments (gère les guillemets)
        try:
            args = shlex.split(cmd.strip())
        except ValueError: 
            print( "opsh: guilemet non fermé", file=sys.stderr) #?
            return last_status, last_bg_pid
        if not args:
            continue

        # Expansion des variables ($?, $!, ${VAR}, $VAR) sur chaque argument
        args = [
            expand_vars(arg, local_vars, last_status, last_bg_pid)
            for arg in args
        ]

        # Affectation simple de variable locale (ex: X=10) quand il n'y a pas de pipe
        if nb_cmds == 1 and len(args) == 1 and "=" in args[0]:
            nom, valeur = args[0].split("=", 1)
            if nom.isidentifier():
                local_vars[nom] = valeur
                return 0, last_bg_pid



         # Si la commande tapée est un alias, on remplace args[0] par la vraie commande
        if args[0] in ALIASES:  
            args[0] = ALIASES[args[0]]
    
        # Gestion des commandes internes (built-ins)
        if args[0] == "quit": # quit remplace exit
            sys.exit(0)
        if args[0] == "go": # go remplace cd
            try:
                """os.chdir(...) change le répertoire courant du processus. """
                os.chdir(args[1] if len(args) > 1 else os.path.expanduser("~"))
                return 0, last_bg_pid
            except Exception as e:
                print(f"opsh: go: {e}", file=sys.stderr)
            return 1, last_bg_pid
        if args[0] == "export":
            if len(args) == 1:
                for k, v in sorted(os.environ.items()):
                    print(f"{k}={v}")
                return 0, last_bg_pid
            for item in args[1:]:
                if "=" in item:
                    nom, valeur = item.split("=", 1)
                    if nom.isidentifier():
                        local_vars[nom] = valeur
                        os.environ[nom] = valeur
                    else:
                        print(f"opsh: export: nom invalide : {nom}", file=sys.stderr)
                        return 1, last_bg_pid
                else:
                    nom = item
                    if not nom.isidentifier():
                        print(f"opsh: export: nom invalide : {nom}", file=sys.stderr)
                        return 1, last_bg_pid
                    if nom in local_vars:
                        os.environ[nom] = local_vars[nom]
                    elif nom not in os.environ:
                        os.environ[nom] = ""
            return 0, last_bg_pid



        # Création d'un pipe sauf pour la dernière commande
        if i < nb_cmds - 1:
            read_fd, write_fd = os.pipe()
        else:
            read_fd, write_fd = None, None

        try : # verifier si le fork() a reussi ou pas, si il a reussi il retourne 0 pour le processus fils et le pid du processus fils pour le processus pere, sinon il retourne -1.
            pid= os.fork() # cree un processus fils
        except OSError:
            print("erreur de la commande fork()")
            sys.exit(-1)

        if pid == 0:
            # processus fils
            
            # un fils d'arrière-plan doit l'ignorer.
            if arriere_plan:
                signal.signal(signal.SIGINT, signal.SIG_IGN)
            else:
                signal.signal(signal.SIGINT, signal.SIG_DFL)
                
            # 1. Redirection de l'entrée depuis la commande précédente
            if input_file != 0:
                os.dup2(input_file, 0)
                os.close(input_file)

            # 2. Redirection de la sortie vers la commande suivante
            if write_fd is not None:
                os.dup2(write_fd, 1)
                os.close(write_fd)
                os.close(read_fd)

             # REDIRECTIONS vers / depuis des fichiers
            args, entree, sortie, ajout = extraire_redirections(args)
            try:
                if entree is not None:
                    fd = os.open(entree, os.O_RDONLY)
                    os.dup2(fd, 0)
                    os.close(fd)
                if sortie is not None:
                    mode = os.O_WRONLY | os.O_CREAT
                    if ajout:
                        mode = mode | os.O_APPEND
                    else:
                        mode = mode | os.O_TRUNC
                    fd = os.open(sortie, mode, 0o644)
                    os.dup2(fd, 1)
                    os.close(fd)
            except OSError as e:
                print(f"opsh: redirection : {e}", file=sys.stderr)
                os._exit(1)
            if not args:
                os._exit(0)

            if args[0] in builtin_affichage:
                builtin(args, historique)
                sys.stdout.flush() #flush() force l'envoi du contenu du tampon(accumulation de print dans le systeme )
                os._exit(0)

            # 3. Exécution du binaire
            try:
                os.execvp(args[0], args)
            except FileNotFoundError:
                print(
                    f"opsh: commande introuvable : {args[0]}", file=sys.stderr
                    )
                os._exit(127) # code eurreur spécifique pour "commande introuvable"
            except Exception as e:
                print(f"opsh: erreur d'exécution : {e}", file=sys.stderr)
                os._exit(1)
        else:
            # --- PROCESSUS PARENT ---
            pids.append(pid)

            # Fermeture des descripteurs inutiles dans le parent
            if input_file != 0:
                os.close(input_file)
            if write_fd is not None:
                os.close(write_fd)

            # L'entrée de la prochaine commande sera la sortie de celle-ci
            input_file = read_fd

    if arriere_plan:
        # On n'attend pas : le shell rend la main tout de suite
        for pid in pids:
            pids_arriere_plan.add(pid)
        last_bg_pid = pids[-1]
        print(f"[arrière-plan] {last_bg_pid}")
        return last_status, last_bg_pid
    else:
        # Attente de la fin de tous les processus enfants
        for pid in pids:
            try:
                os.waitpid(pid, 0)
            except ChildProcessError:
                pass

    # Attente de la fin de tous les processus enfants et récupération du code retour ($?)
    new_status = last_status
    for pid in pids:
        try:
            _, status = os.waitpid(pid, 0)
            if os.WIFEXITED(status):
                new_status = os.WEXITSTATUS(status)
            elif os.WIFSIGNALED(status):
                new_status = 128 + os.WTERMSIG(status)
        except ChildProcessError:
            pass

    return new_status, last_bg_pid


    


""" Le signal SIGCHLD est envoyé automatiquement par le système d'exploitation à un processus parent dès 
qu'un de ses processus enfants se termine, s'arrête ou reprend."""
"""Le signal SIGINT = Interrupt. Envoyé par le terminal pour arrêter le processus au premier plan(Ctrl+c) """

def sigchld(num_signal, frame):
    """Gestion du signal SIGCHLD pour éviter les processus zombies."""
    while True:
        try: 
            pid, status = os.waitpid(-1, os.WNOHANG) #attend la terminaison de n'importe quel processus enfant ne bloque pas le shell si y'a plus denfant
            if pid == 0:  # Aucun enfant terminé
                break
        except ChildProcessError:
            break  # Aucun enfant à attendre



def expand_vars(token, local_vars, last_status, last_bg_pid):
    def _lookup(name):
        if name in local_vars:
            return local_vars[name]
        if name in os.environ:
            return os.environ[name]
        return ""

    token = token.replace("$?", str(last_status))
    bg_str = str(last_bg_pid) if last_bg_pid is not None else ""
    token = token.replace("$!", bg_str)
    token = re.sub(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}", lambda m: _lookup(m.group(1)), token)
    token = re.sub(r"\$([A-Za-z_][A-Za-z0-9_]*)", lambda m: _lookup(m.group(1)), token)
    return token



 # Jalon 5 
FICHIER_RC = os.path.expanduser("~/.opshrc")           # exécuté au démarrage
FICHIER_HIST = os.path.expanduser("~/.opsh_history")   # historique conservé
 
COMMANDES = ["go", "path", "say", "past", "info", "osinfo", "quit"] + list(ALIASES)
 
 
# 1. Substitution de commande : $(...) 
def capturer_sortie(commande, historique, local_vars, last_status, last_bg_pid):
    """Exécute 'commande' et renvoie ce qu'elle a affiché (texte)."""
    lecture, ecriture = os.pipe()
    pid = os.fork()
    if pid == 0:
        # fils : sa sortie standard part dans le tube
        os.close(lecture)
        os.dup2(ecriture, 1)
        os.close(ecriture)
        signal.signal(signal.SIGINT, signal.SIG_DFL)
        try:
            pipeline_fork(commande.split("->"), historique, local_vars,last_status,last_bg_pid)
        finally:
            sys.stdout.flush()
            os._exit(0)          # le fils ne doit jamais revenir dans la boucle du shell
    # père : il lit le tube jusqu'à la fin
    os.close(ecriture)           # sinon on ne verrait jamais la fin de fichier
    morceaux = []
    while True:
        bloc = os.read(lecture, 4096)
        if not bloc:
            break
        morceaux.append(bloc)
    os.close(lecture)
    try:
        os.waitpid(pid, 0)
    except ChildProcessError:
        pass
    texte = b"".join(morceaux).decode(errors="replace")
    # On découpe en mots (comme Bash) et on protège chaque mot avec shlex.quote :
    # sinon une apostrophe dans la sortie (d'Exploitation) casserait shlex.split plus tard.
    return " ".join(shlex.quote(mot) for mot in texte.split())
 
 
def substituer(ligne, historique, local_vars, last_status, last_bg_pid):
    """Remplace chaque $(cmd) ou `cmd` par la sortie de cmd (les plus internes d'abord)."""
    motif_dollar = re.compile(r"\$\(([^()]*)\)")
    motif_backtick = re.compile(r"`([^`]*)`")
    for _ in range(10):          # limite pour éviter une boucle infinie
        nouvelle = motif_dollar.sub(lambda m: capturer_sortie(m.group(1), historique, local_vars, last_status, last_bg_pid), ligne)
        nouvelle = motif_backtick.sub(lambda m: capturer_sortie(m.group(1), historique, local_vars, last_status, last_bg_pid), nouvelle)
        if nouvelle == ligne:
            break
        ligne = nouvelle
    return ligne
 
 
#_____________ Traitement d'une ligne (utilisé par le REPL et par .opshrc)
def traiter_ligne(entree, historique, local_vars, last_status, last_bg_pid):
    entree = substituer(entree, historique, local_vars, last_status, last_bg_pid)
    arriere_plan = False
    if entree.endswith("&"):
        arriere_plan = True
        entree = entree[:-1].strip()
        if not entree:
            return last_status, last_bg_pid
    commandes = entree.split("->")
    return pipeline_fork(
        commandes, historique, local_vars, last_status, last_bg_pid, arriere_plan=arriere_plan
    )
 
 
# 2. Fichier de configuration .opshrc 
def charger_rc(historique):
    if not os.path.exists(FICHIER_RC):
        return
    with open(FICHIER_RC, encoding="utf-8") as f:
        for ligne in f:
            ligne = ligne.strip()
            if ligne == "" or ligne.startswith("#"):    # lignes vides et commentaires
                continue
            traiter_ligne(ligne, historique, local_vars, last_status, last_bg_pid)
 
 
#3 et 4. Historique (flèches) et complétion (Tab)
def completer(texte, etat):
    """Appelée par readline : renvoie la proposition numéro 'etat', ou None."""
    avant = readline.get_line_buffer()[:readline.get_begidx()]
    avant = avant.split("->")[-1]            # après un "->", on est au début d'une commande
    if avant.strip() == "":
        candidats = [c for c in COMMANDES if c.startswith(texte)]
    else:
        dossier, prefixe = os.path.split(texte)
        try:
            noms = os.listdir(dossier if dossier else ".")
        except OSError:
            noms = []
        candidats = []
        for nom in noms:
            if nom.startswith(prefixe):
                chemin = os.path.join(dossier, nom) if dossier else nom
                if os.path.isdir(chemin):
                    chemin += "/"
                candidats.append(chemin)
    candidats.sort()
    if etat < len(candidats):
        return candidats[etat]
    return None
 
 
def configurer_readline():
    readline.set_completer(completer)
    readline.set_completer_delims(" \t\n")      # pour garder "/" et "." dans le mot
    readline.parse_and_bind("tab: complete")
    try:
        readline.read_history_file(FICHIER_HIST)
    except FileNotFoundError:
        pass
    atexit.register(readline.write_history_file, FICHIER_HIST)
 



def repl():

    signal.signal(signal.SIGINT, signal.SIG_IGN) # # le shell ne meurt pas avec Ctrl+C
    signal.signal(signal.SIGCHLD, sigchld)
    configurer_readline()
    historique = []   #liste des commandes tapées (pour "past")
    charger_rc(historique)

    local_vars = {}      # variables locales au shell (NOM=valeur)
    last_status = 0      # code de retour de la dernière commande ($?)
    last_bg_pid = None   # PID du dernier processus en arrière-plan ($!)
    while True:
        try:
            # 1. Prompt & Lecture
            entree = input(chemins()).strip()     
            if not entree:
                continue
            historique.append(entree)
            last_status, last_bg_pid = traiter_ligne(entree, historique, local_vars, last_status, last_bg_pid)

             

        except EOFError:  # Gestion de Ctrl+D
            print()
            break
        except KeyboardInterrupt:  # Gestion de Ctrl+C
            print()
            continue



if __name__ == "__main__":
    repl()







