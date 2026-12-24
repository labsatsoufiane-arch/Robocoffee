#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RoboCoffee — test de liaison PLCSIM <-> Python (jalon J0)
=========================================================
A lancer depuis WSL2 Ubuntu 22.04, apres avoir demarre dans cet ordre :
  1. NetToPLCsim en administrateur  (il capture le port 102)
  2. TIA Portal, PLCSIM, chargement Materiel ET logiciel, CPU en RUN
  3. Retour dans NetToPLCsim : Add -> rack 0, slot 1 -> Start Server

    python3 test_liaison.py              # detecte l'IP de l'hote Windows
    python3 test_liaison.py 192.168.1.20 # ou force une IP

Sortie attendue : 5 tests OK et « JALON J0 ATTEINT ».
"""
import socket
import subprocess
import sys

RACK, SLOT, PORT = 0, 1, 102
DB_CMD, DB_ETAT = 10, 11          # DB10 Cmd_PC (PC -> API), DB11 Etat_API (API -> PC)
TAILLE_CMD, TAILLE_ETAT = 10, 18  # octets a lire dans chaque DB

VERT, ROUGE, JAUNE, GRIS, RAZ = "\033[92m", "\033[91m", "\033[93m", "\033[90m", "\033[0m"
ok = lambda m: print(f"  {VERT}[ OK ]{RAZ} {m}")
ko = lambda m: print(f"  {ROUGE}[ KO ]{RAZ} {m}")
info = lambda m: print(f"  {GRIS}       {m}{RAZ}")


def ip_hote_windows() -> str:
    """En mode NAT, la passerelle par defaut de WSL est l'hote Windows.
    Cette adresse change a chaque redemarrage : on la recalcule a chaque lancement."""
    try:
        sortie = subprocess.check_output(
            "ip route show default", shell=True, text=True, stderr=subprocess.DEVNULL)
        return sortie.split()[2]
    except Exception:
        return "127.0.0.1"


# ---------------------------------------------------------------- causes connues
CAUSES = [
    ("function refused by CPU",
     "PUT/GET n'est pas autorise, ou la configuration MATERIELLE n'a pas ete rechargee.",
     "CPU > Proprietes > Protection et securite > Mecanismes de connexion : cocher "
     "« Autoriser l'acces via communication PUT/GET ». Niveau d'acces : Acces complet, "
     "sans mot de passe. Puis recharger MATERIEL ET LOGICIEL dans PLCSIM."),
    ("Address out of range",
     "Le DB est encore en acces OPTIMISE, ou il est plus court que ce qu'on lit.",
     "Proprietes du DB > Attributs : DECOCHER « Acces au bloc optimise », compiler, "
     "recharger. Une colonne Decalage doit apparaitre dans l'editeur du DB."),
    ("Item not available",
     "Le DB n'existe pas dans la CPU simulee.",
     "Verifier le numero du DB et recharger le logiciel."),
    ("Function not available",
     "Fonction non supportee par les S7-1200/1500.",
     "N'utiliser que db_read et db_write."),
    ("Connection timed out",
     "Rien n'ecoute sur le port 102 a cette adresse.",
     "NetToPLCsim doit etre lance EN ADMINISTRATEUR et AVANT tout logiciel Siemens, "
     "puis Start Server apres avoir ajoute l'instance. Verifier aussi le pare-feu Windows."),
    ("Unreachable peer",
     "L'adresse visee n'est pas joignable depuis WSL.",
     "Verifier l'IP, et que la « Network IP Address » de NetToPLCsim est bien celle-la."),
    ("recv TCP",
     "Rack ou slot incorrect, ou instance NetToPLCsim mal configuree.",
     "Rack 0 et slot 1 pour un S7-1500."),
]


def expliquer(err: str) -> None:
    txt = str(err)
    ko(f"Erreur : {txt}")
    for motif, cause, remede in CAUSES:
        if motif.lower() in txt.lower():
            print(f"  {JAUNE}  Cause probable :{RAZ} {cause}")
            print(f"  {JAUNE}  A faire        :{RAZ} {remede}")
            return
    print(f"  {JAUNE}  Cause non reconnue. Note le message tel quel dans le journal d'essais.{RAZ}")


def main() -> int:
    print("\n" + "=" * 72)
    print("  RoboCoffee — test de liaison PLCSIM vers Python   (jalon J0)")
    print("=" * 72 + "\n")

    ip = sys.argv[1] if len(sys.argv) > 1 else ip_hote_windows()

    # --- 1. la bibliotheque -------------------------------------------------
    print("1. Bibliotheque python-snap7")
    try:
        import snap7
        from snap7.util import get_bool, get_int, get_real, set_int
        v = getattr(snap7, "__version__", "inconnue")
        if str(v).startswith("2."):
            ok(f"python-snap7 {v}")
        else:
            ko(f"python-snap7 {v} — il faut une 2.x pour cohabiter avec rclpy en Python 3.10")
            info('Corriger avec :  python3 -m pip install --user "python-snap7<3"')
            return 1
    except ImportError:
        ko("python-snap7 n'est pas installe")
        info('python3 -m pip install --user "python-snap7<3"')
        return 1

    # --- 2. le port 102 -----------------------------------------------------
    print(f"\n2. Port {PORT} sur l'hote Windows ({ip})")
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(3)
    joignable = s.connect_ex((ip, PORT)) == 0
    s.close()
    if joignable:
        ok(f"{ip}:{PORT} repond")
    else:
        ko(f"{ip}:{PORT} ne repond pas")
        info("NetToPLCsim doit afficher RUNNING, et sa fenetre doit rester ouverte.")
        info("Pare-feu, en PowerShell administrateur :")
        info('  New-NetFirewallRule -DisplayName "S7 TCP102 depuis WSL" -Direction Inbound '
             "-Protocol TCP -LocalPort 102 -RemoteAddress 172.16.0.0/12 -Action Allow -Profile Any")
        return 1

    # --- 3. la connexion S7 -------------------------------------------------
    print(f"\n3. Connexion S7 (rack {RACK}, slot {SLOT})")
    client = snap7.client.Client()
    try:
        client.connect(ip, RACK, SLOT)
        ok("connecte a la CPU simulee")
    except Exception as e:
        expliquer(e)
        return 1

    code = 0
    try:
        # --- 4. lecture de DB11 --------------------------------------------
        print(f"\n4. Lecture de DB{DB_ETAT} (Etat_API), {TAILLE_ETAT} octets")
        try:
            buf = client.db_read(DB_ETAT, 0, TAILLE_ETAT)
            ok(f"lu : {buf.hex(' ')}")
            info(f"Machine_Prete   = {get_bool(buf, 0, 0)}")
            info(f"Cycle_En_Cours  = {get_bool(buf, 0, 1)}")
            info(f"Cafe_Pret       = {get_bool(buf, 0, 2)}")
            info(f"Req_Gobelet     = {get_bool(buf, 0, 3)}")
            info(f"Defaut_Actif    = {get_bool(buf, 0, 4)}")
            info(f"Num_Etape       = {get_int(buf, 2)}")
            info(f"Niveau_Eau      = {get_real(buf, 8):.1f} %")
            info(f"Temperature     = {get_real(buf, 12):.1f} deg")
        except Exception as e:
            expliquer(e)
            return 1

        # --- 5. aller-retour d'ecriture sur DB10 ----------------------------
        print(f"\n5. Ecriture puis relecture dans DB{DB_CMD} (Cmd_PC)")
        try:
            avant = client.db_read(DB_CMD, 0, TAILLE_CMD)
            temoin = 1234
            essai = bytearray(avant)
            set_int(essai, 2, temoin)            # Cmd_ID_Commande
            client.db_write(DB_CMD, 0, essai)
            relu = client.db_read(DB_CMD, 0, TAILLE_CMD)
            if get_int(relu, 2) == temoin:
                ok(f"Cmd_ID_Commande ecrit puis relu a {temoin}")
                client.db_write(DB_CMD, 0, avant)   # on remet la valeur d'origine
                info("valeur d'origine restauree")
            else:
                ko(f"relu {get_int(relu, 2)} au lieu de {temoin}")
                code = 1
        except Exception as e:
            expliquer(e)
            return 1
    finally:
        client.disconnect()

    print("\n" + "=" * 72)
    if code == 0:
        print(f"  {VERT}JALON J0 ATTEINT{RAZ} — la liaison fonctionne dans les deux sens.")
        print("  A faire maintenant :")
        print("    - capture d'ecran de cette console et de la table de visualisation TIA")
        print("    - ligne dans l'onglet « Journal d'essais » du classeur de suivi")
        print("    - cocher J0 dans l'onglet « Jalons techniques »")
    else:
        print(f"  {ROUGE}JALON J0 NON ATTEINT{RAZ} — note le message ci-dessus dans le journal d'essais.")
    print("=" * 72 + "\n")
    return code


if __name__ == "__main__":
    sys.exit(main())
