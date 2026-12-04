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

def _split_top_level_semicolons(texte):
    """Découpe sur ';' hors guillemets simples/doubles."""
    morceaux = []
    courant = []
    quote = None
    i = 0
    while i < len(texte):
        ch = texte[i]
        if quote:
            courant.append(ch)
            if ch == quote:
                quote = None
        else:
            if ch in ("'", '"'):
                quote = ch
                courant.append(ch)
            elif ch == ";":
                morceaux.append("".join(courant).strip())
                courant = []
            else:
                courant.append(ch)
        i += 1
    reste = "".join(courant).strip()
    if reste:
        morceaux.append(reste)
    return morceaux


def _normaliser_lignes_bloc(lignes):
    """Éclate les mots-clés collés sur ';' (ex: 'if cmd; then' -> 'if cmd', 'then')."""
    sortie = []
    for ligne in lignes:
        for morceau in _split_top_level_semicolons(ligne):
            if not morceau or morceau.startswith("#"):
                continue
            m_if = re.match(r"^(if\b.+?)\s+then$", morceau)
            if m_if:
                sortie.append(m_if.group(1).strip())
                sortie.append("then")
                continue
            m_do = re.match(r"^((?:for|while)\b.+?)\s+do$", morceau)
            if m_do:
                sortie.append(m_do.group(1).strip())
                sortie.append("do")
                continue
            sortie.append(morceau)
    return sortie


def _est_debut_structure(ligne):
    s = ligne.strip()
    return bool(
        re.match(r"^if\b", s)
        or re.match(r"^for\b", s)
        or re.match(r"^while\b", s)
    )


def _collecter_bloc(premiere_ligne, iter_lignes, prompt_suite="... "):
    """Collecte les lignes d'une structure if/for/while jusqu'à sa fermeture."""
    collectees = [premiere_ligne]
    profondeur = 0

    for partie in _normaliser_lignes_bloc([premiere_ligne]):
        if re.match(r"^(if|for|while)\b", partie):
            profondeur += 1
        elif partie in ("fi", "done"):
            profondeur -= 1

    while profondeur > 0:
        try:
            suivante = next(iter_lignes)
        except StopIteration:
            raise SyntaxError("structure de contrôle non fermée (fi ou done manquant)")

        if prompt_suite is not None and not isinstance(iter_lignes, list):
            pass
        collectees.append(suivante)
        for partie in _normaliser_lignes_bloc([suivante]):
            if re.match(r"^(if|for|while)\b", partie):
                profondeur += 1
            elif partie in ("fi", "done"):
                profondeur -= 1

    return collectees


def _executer_liste_instructions(instructions, historique, local_vars, last_status, last_bg_pid):
    """Exécute une liste de lignes/sous-blocs déjà normalisés."""
    idx = 0
    n = len(instructions)

    while idx < n:
        courante = instructions[idx].strip()
        if not courante or courante.startswith("#"):
            idx += 1
            continue

        # --- Structure IF / THEN / [ELSE] / FI ---
        if re.match(r"^if\b", courante):
            cond_cmd = courante[2:].strip()
            idx += 1
            if idx >= n or instructions[idx].strip() != "then":
                raise SyntaxError("attendu 'then' après 'if'")
            idx += 1

            then_bloc = []
            else_bloc = []
            dans_else = False
            prof = 1

            while idx < n and prof > 0:
                tok = instructions[idx].strip()
                if re.match(r"^(if|for|while)\b", tok):
                    prof += 1
                    if dans_else:
                        else_bloc.append(tok)
                    else:
                        then_bloc.append(tok)
                elif tok in ("fi", "done"):
                    prof -= 1
                    if prof == 0:
                        if tok != "fi":
                            raise SyntaxError("attendu 'fi' pour fermer 'if'")
                        idx += 1
                        break
                    if dans_else:
                        else_bloc.append(tok)
                    else:
                        then_bloc.append(tok)
                elif tok == "else" and prof == 1 and not dans_else:
                    dans_else = True
                else:
                    if dans_else:
                        else_bloc.append(tok)
                    else:
                        then_bloc.append(tok)
                idx += 1
            else:
                raise SyntaxError("'fi' manquant pour 'if'")

            cond_status, last_bg_pid = exec_line(
                cond_cmd, historique, local_vars, last_status, last_bg_pid, record_history=False
            )
            if cond_status == 0:
                last_status, last_bg_pid = _executer_liste_instructions(
                    then_bloc, historique, local_vars, cond_status, last_bg_pid
                )
            else:
                last_status, last_bg_pid = _executer_liste_instructions(
                    else_bloc, historique, local_vars, cond_status, last_bg_pid
                )
            continue

        # --- Structure FOR var IN items... / DO / DONE ---
        if re.match(r"^for\b", courante):
            m = re.match(r"^for\s+([A-Za-z_][A-Za-z0-9_]*)\s+in\s+(.*)$", courante)
            if not m:
                raise SyntaxError("syntaxe attendue : for VAR in val1 val2 ...")
            var_nom = m.group(1)
            items_bruts = m.group(2).strip()

            idx += 1
            if idx >= n or instructions[idx].strip() != "do":
                raise SyntaxError("attendu 'do' après 'for ... in ...'")
            idx += 1

            corps = []
            prof = 1
            while idx < n and prof > 0:
                tok = instructions[idx].strip()
                if re.match(r"^(if|for|while)\b", tok):
                    prof += 1
                    corps.append(tok)
                elif tok in ("fi", "done"):
                    prof -= 1
                    if prof == 0:
                        if tok != "done":
                            raise SyntaxError("attendu 'done' pour fermer 'for'")
                        idx += 1
                        break
                    corps.append(tok)
                else:
                    corps.append(tok)
                idx += 1
            else:
                raise SyntaxError("'done' manquant pour 'for'")

            try:
                raw_tokens = shlex.split(items_bruts) if items_bruts else []
            except ValueError:
                raise SyntaxError("guillemet non fermé dans 'for'")

            valeurs = [
                expand_vars(t, local_vars, last_status, last_bg_pid)
                for t in raw_tokens
            ]

            for val in valeurs:
                local_vars[var_nom] = val
                last_status, last_bg_pid = _executer_liste_instructions(
                    corps, historique, local_vars, last_status, last_bg_pid
                )
            continue

        # --- Structure WHILE cond / DO / DONE ---
        if re.match(r"^while\b", courante):
            cond_cmd = courante[5:].strip()
            idx += 1
            if idx >= n or instructions[idx].strip() != "do":
                raise SyntaxError("attendu 'do' après 'while'")
            idx += 1

            corps = []
            prof = 1
            while idx < n and prof > 0:
                tok = instructions[idx].strip()
                if re.match(r"^(if|for|while)\b", tok):
                    prof += 1
                    corps.append(tok)
                elif tok in ("fi", "done"):
                    prof -= 1
                    if prof == 0:
                        if tok != "done":
                            raise SyntaxError("attendu 'done' pour fermer 'while'")
                        idx += 1
                        break
                    corps.append(tok)
                else:
                    corps.append(tok)
                idx += 1
            else:
                raise SyntaxError("'done' manquant pour 'while'")

            while True:
                cond_status, last_bg_pid = exec_line(
                    cond_cmd, historique, local_vars, last_status, last_bg_pid, record_history=False
                )
                if cond_status != 0:
                    last_status = cond_status
                    break
                last_status, last_bg_pid = _executer_liste_instructions(
                    corps, historique, local_vars, cond_status, last_bg_pid
                )
            continue

        # --- Commande simple / pipeline ---
        last_status, last_bg_pid = exec_line(
            courante, historique, local_vars, last_status, last_bg_pid, record_history=False
        )
        idx += 1

    return last_status, last_bg_pid


def exec_structure_depuis_flux(premiere_ligne, iter_lignes, historique, local_vars, last_status, last_bg_pid, interactive=False):
    """Lit un bloc complet (if/for/while) depuis un itérateur de lignes et l'exécute."""
    if interactive:
        lignes_bloc = [premiere_ligne]
        prof = 0
        for p in _normaliser_lignes_bloc([premiere_ligne]):
            if re.match(r"^(if|for|while)\b", p):
                prof += 1
            elif p in ("fi", "done"):
                prof -= 1
        while prof > 0:
            suite = input("... ")
            lignes_bloc.append(suite)
            for p in _normaliser_lignes_bloc([suite]):
                if re.match(r"^(if|for|while)\b", p):
                    prof += 1
                elif p in ("fi", "done"):
                    prof -= 1
    else:
        lignes_bloc = _collecter_bloc(premiere_ligne, iter_lignes)

    instructions = _normaliser_lignes_bloc(lignes_bloc)
    return _executer_liste_instructions(
        instructions, historique, local_vars, last_status, last_bg_pid
    )
def exec_line(ligne, historique, local_vars, last_status, last_bg_pid, record_history=True):
    """Exécute une ligne de commande opsh et retourne (last_status, last_bg_pid)."""
    entree = ligne.strip()
    if not entree or entree.startswith("#"):
        return last_status, last_bg_pid

    if record_history:
        historique.append(entree)

    commandes = entree.split("->")
    return pipeline_fork(
        commandes, historique, local_vars, last_status, last_bg_pid
    )


def run_script(chemin_fichier):
    """Exécute un fichier script .opsh ligne par ligne (avec blocs if/for/while)."""
    historique = []
    local_vars = {}
    last_status = 0
    last_bg_pid = None

    try:
        with open(chemin_fichier, "r", encoding="utf-8") as f:
            lignes_num = list(enumerate(f, 1))
            i = 0
            while i < len(lignes_num):
                numero_ligne, ligne = lignes_num[i]
                stripped = ligne.strip()
                try:
                    if _est_debut_structure(stripped):
                        historique.append(stripped)
                        bloc_lignes = [ligne]
                        prof = 0
                        for p in _normaliser_lignes_bloc([ligne]):
                            if re.match(r"^(if|for|while)\b", p):
                                prof += 1
                            elif p in ("fi", "done"):
                                prof -= 1
                        i += 1
                        while prof > 0 and i < len(lignes_num):
                            _, l_suiv = lignes_num[i]
                            bloc_lignes.append(l_suiv)
                            for p in _normaliser_lignes_bloc([l_suiv]):
                                if re.match(r"^(if|for|while)\b", p):
                                    prof += 1
                                elif p in ("fi", "done"):
                                    prof -= 1
                            i += 1
                        if prof != 0:
                            raise SyntaxError("structure de contrôle non fermée")

                        instructions = _normaliser_lignes_bloc(bloc_lignes)
                        last_status, last_bg_pid = _executer_liste_instructions(
                            instructions, historique, local_vars, last_status, last_bg_pid
                        )
                    else:
                        last_status, last_bg_pid = exec_line(
                            ligne,
                            historique,
                            local_vars,
                            last_status,
                            last_bg_pid,
                            record_history=True,
                        )
                        i += 1
                except SystemExit as e:
                    sys.exit(e.code if e.code is not None else 0)
                except Exception as e:
                    print(f"opsh: {chemin_fichier}: ligne {numero_ligne}: {e}", file=sys.stderr)
                    last_status = 1
                    i += 1
    except FileNotFoundError:
        print(f"opsh: impossible d'ouvrir le script '{chemin_fichier}'", file=sys.stderr)
        sys.exit(1)
    except OSError as e:
        print(f"opsh: erreur lecture '{chemin_fichier}': {e}", file=sys.stderr)
        sys.exit(1)

def repl():
    historique = []      # liste des commandes tapées (pour "past")
    local_vars = {}      # variables locales au shell (NOM=valeur)
    last_status = 0      # code de retour de la dernière commande ($?)
    last_bg_pid = None   # PID du dernier processus en arrière-plan ($!)

    while True:
        try:
            entree = input("opsh> ")
            last_status, last_bg_pid = exec_line(
                entree,
                historique,
                local_vars,
                last_status,
                last_bg_pid,
                record_history=True,
            )
        except EOFError:  # Gestion de Ctrl+D
            print()
            break
        except KeyboardInterrupt:  # Gestion de Ctrl+C
            print()
            continue


if __name__ == "__main__":
    if len(sys.argv) > 1:
        run_script(sys.argv[1])
    else:
        repl()