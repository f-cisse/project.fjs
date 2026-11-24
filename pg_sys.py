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
import sys
import os
import shlex
import subprocess
import signal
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
        print(
            "Builtins : go, quit, path, say, info, past, osinfo | Alias : list, show, copy, move, del, newdir, newfile"
        )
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

def repl():

    signal.signal(signal.SIGINT, signal.SIG_IGN) # # le shell ne meurt pas avec Ctrl+C
    signal.signal(signal.SIGCHLD, sigchld)

    historique = []   #liste des commandes tapées (pour "past")
    while True:
        try:
            # 1. Prompt & Lecture
            entree = input(chemins()).strip()     
            if not entree:
                continue
            historique.append(entree)



            # Détection du "&" a la fin de la ligne de commande
            arriere_plan = False
            if entree.endswith("&"):
                arriere_plan = True
                entree = entree[:-1].strip()
                if not entree:
                    continue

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







