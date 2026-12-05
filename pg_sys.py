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


def analyser_redirections(args):
    nouvelle_args = []
    fichier_entree = None
    fichier_sortie = None
    mode_sortie = None

    i = 0

    while i < len(args):

        if args[i] in ("<", ">", ">>"):

            operateur = args[i]

            if i + 1 >= len(args) or args[i + 1] in ("<", ">", ">>"):
                raise ValueError("nom de fichier manquant")

            nom_fichier = args[i + 1]

            if operateur == "<":
                fichier_entree = nom_fichier

            elif operateur == ">":
                fichier_sortie = nom_fichier
                mode_sortie = "ecraser"

            elif operateur == ">>":
                fichier_sortie = nom_fichier
                mode_sortie = "ajouter"

            i += 2

        else:
            nouvelle_args.append(args[i])
            i += 1

    return nouvelle_args, fichier_entree, fichier_sortie, mode_sortie

def pipeline_fork(commandes,historique):
    nb_cmds = len(commandes)  # 
    pids = []
    input_file = 0  # Entrée standard initiale (stdin = 0)
    for i, cmd in enumerate(commandes):
        # Découpage sécurisé des arguments (gère les guillemets)
        try:
            args = shlex.split(cmd.strip())
        except ValueError: 
            print( "opsh: guilemet non fermé", file=sys.stderr) #?
            return
        if not args:
            continue
        try:
            args, fichier_entree, fichier_sortie, mode_sortie = analyser_redirections(args)
        except ValueError as e:
            print(f"opsh: {e}", file=sys.stderr)
            return

        if not args:
            continue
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
            except Exception as e:
                print(f"opsh: go: {e}", file=sys.stderr)
            return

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
            # 1. Redirection de l'entrée depuis la commande précédente
            if input_file != 0:
                os.dup2(input_file, 0)
                os.close(input_file)

            # 2. Redirection de la sortie vers la commande suivante
            if write_fd is not None:
                os.dup2(write_fd, 1)
                os.close(write_fd)
                os.close(read_fd)  
 
            if fichier_entree is not None:
                fd = os.open(fichier_entree, os.O_RDONLY)
                os.dup2(fd, 0)
                os.close(fd)

            if fichier_sortie is not None:
                flags = os.O_WRONLY | os.O_CREAT
                if mode_sortie == "ajouter":
                    flags |= os.O_APPEND
                else:s
                    flags |= os.O_TRUNC

                fd = os.open(fichier_sortie, flags, 0o666)
                os.dup2(fd, 1)
                os.close(fd)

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

    # Attente de la fin de tous les processus enfants
    for pid in pids:
        os.waitpid(pid, 0)

"""" -----------------------------"""


def repl():
    historique = []   #liste des commandes tapées (pour "past")
    while True:
        try:
            # 1. Prompt & Lecture
            entree = input("opsh> ").strip()
            if not entree:
                continue
            historique.append(entree)

            # 2. Découpage par '->'
            commandes = entree.split("->")

            # 3. Exécution
            pipeline_fork(commandes,historique)

        except EOFError:  # Gestion de Ctrl+D
            print()
            break
        except KeyboardInterrupt:  # Gestion de Ctrl+C
            print()
            continue


if __name__ == "__main__":
    repl()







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
