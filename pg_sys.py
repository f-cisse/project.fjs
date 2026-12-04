""" Les processus (fork()) """
# permet de cree un processus fils a partir d'un processus pere, 
# le processus fils est une copie du processus pere, il herite de son environnement et de ses variables. 

""" il nous faut importer la blibliopteque  'os' , celle ci permet 
de gere les signaux , les processus, acceder au systeme de  fichiers, gere les groupe et les utilisateurs"""

"""Le module sys est un module natif de Python qui permet d'interagir
 directement avec l'interpréteur et l'environnement d'exécution """

""" Le module natif shlex  permet de découper et sécuriser des 
chaînes de caractères comme le ferait un terminal Unix"""
import sys
import os
import shlex
import time 
import re
# rappel: pid = id du processus, et ppid = parent du pid précédent
#pid = os.getpid()
#ppid = os.getppid() 
#print( "je suis le processus", pid, "et mon pere est", ppid)
#time.sleep(15)
"""_____________________________________________________________________________________________________________________"""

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
        print(
            "Builtins : go, quit, path, say, info, past, osinfo | Alias : list, show, copy, move, del, newdir, newfile"
        )
    elif args[0] == "past":
        for i, cmd in enumerate(historique, 1):
            print(f" {i}  {cmd}")

"""____________________________________________________________________________________________________________________________"""
def pipeline_fork(commandes, historique, local_vars, last_status, last_bg_pid):
    nb_cmds = len(commandes)
    pids = []
    input_file = 0  # Entrée standard initiale (stdin = 0)

    for i, cmd in enumerate(commandes):
        # Découpage sécurisé des arguments (gère les guillemets)
        try:
            args = shlex.split(cmd.strip())
        except ValueError:
            print("opsh: guilemet non fermé", file=sys.stderr)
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
        if args[0] == "quit":  # quit remplace exit
            sys.exit(0)
        if args[0] == "go":  # go remplace cd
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

        try:  # verifier si le fork() a reussi ou pas, si il a reussi il retourne 0 pour le processus fils et le pid du processus fils pour le processus pere, sinon il retourne -1.
            pid = os.fork()  # cree un processus fils
        except OSError:
            print("erreur de la commande fork()")
            sys.exit(-1)

        if pid == 0:
            # processus fils
            # 1. Redirection de l'entrée depuis la commande précédente
            if input_file != 0:
                os.dup2(input_file, 0)
                os.close(input_file)

            # 2. Redirection de la sortie vers la commande suivante
            if write_fd is not None:
                os.dup2(write_fd, 1)
                os.close(write_fd)
                os.close(read_fd)

            if args[0] in builtin_affichage:
                builtin(args, historique)
                sys.stdout.flush()  # flush() force l'envoi du contenu du tampon(accumulation de print dans le systeme )
                os._exit(0)

            # 3. Exécution du binaire
            try:
                os.execvp(args[0], args)
            except FileNotFoundError:
                print(
                    f"opsh: commande introuvable : {args[0]}", file=sys.stderr
                )
                os._exit(127)  # code eurreur spécifique pour "commande introuvable"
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

    # Attente de la fin de tous les processus enfants et récupération du code retour ($?)
    new_status = last_status
    for pid in pids:
        _, status = os.waitpid(pid, 0)
        if os.WIFEXITED(status):
            new_status = os.WEXITSTATUS(status)
        elif os.WIFSIGNALED(status):
            new_status = 128 + os.WTERMSIG(status)

    return new_status, last_bg_pid




""" ____________________________________________________________________"""
'''try : # verifier si le fork() a reussi ou pas, si il a reussi il retourne 0 pour le processus fils et le pid du processus fils pour le processus pere, sinon il retourne -1.
    p= os.fork() # cree un processus fils
except OSError:
    print("erreur de la commande fork()")
    sys.exit(-1)
if p==0: # processus fils
    print("je suis le processus fils", os.getpid(), "et mon pere est", os.getppid())
else:
    print("je suis le processus pere", os.getpid(), "et mon fils est", p)'''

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

def repl():
    historique = []      # liste des commandes tapées (pour "past")
    local_vars = {}      # variables locales au shell (NOM=valeur)
    last_status = 0      # code de retour de la dernière commande ($?)
    last_bg_pid = None   # PID du dernier processus en arrière-plan ($!)

    while True:
        try:
            # 1. Prompt & Lecture
            entree = input("opsh> ").strip()
            if not entree:
                continue
            historique.append(entree)

            # 2. Découpage par '->'
            commandes = entree.split("->")

            # 3. Exécution et mise à jour de l'état ($? et $!)
            last_status, last_bg_pid = pipeline_fork(
                commandes, historique, local_vars, last_status, last_bg_pid
            )

        except EOFError:  # Gestion de Ctrl+D
            print()
            break
        except KeyboardInterrupt:  # Gestion de Ctrl+C
            print()
            continue
if __name__ == "__main__":
    repl()