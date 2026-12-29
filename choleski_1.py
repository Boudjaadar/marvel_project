import sqlite3
import json

from resolution import resoudre, sauvegarder_energies

# Charger les noms des nombres quantiques et l'état fondamental depuis Qnames.json
with open('Qnames.json', 'r') as f:
    qnames_data = json.load(f)
    noms = qnames_data['quantum_names']
    fondamental = tuple(qnames_data['ground_state_numbers'])  # Convertir en tuple

# Lire ground_energy_status depuis le clavier
ground_energy_status = int(input("Entrez la valeur de ground_energy_status (0 'fixed' ou 1 'free') : "))
if ground_energy_status not in [0, 1]:
    raise ValueError("La valeur de ground_energy_status doit être 0 ou 1.")

# Se connecter à la base de données SQLite
conn = sqlite3.connect('marvel.db')
cursor = conn.cursor()

# La table components est créée et remplie par spect_net2.py
if not cursor.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'components'").fetchone():
    raise SystemExit("La table 'components' n'existe pas : exécutez d'abord spect_net2.py.")

# Récupérer la liste des composantes connexes
components = cursor.execute('SELECT DISTINCT component FROM components ORDER BY component').fetchall()

# Boucle sur chaque composante connexe
for (component_id,) in components:
    print(f"\nTraitement de la composante connexe {component_id}...")
    transitions = cursor.execute('''
        SELECT wavenumber, uncertainty, quantum_numbers_up, quantum_numbers_low
        FROM components
        WHERE component = ?
        ORDER BY id
    ''', (component_id,)).fetchall()

    try:
        niveaux, A, _ = resoudre(transitions, fondamental, ground_energy_status)
    except Exception as e:
        print(f"Erreur lors de la résolution du système linéaire pour la composante {component_id} : {e}")
        continue

    print(f"Taille de la matrice A pour la composante {component_id} : {A.shape}")
    if niveaux['relative'].any():
        print("⚠️ Énergies relatives : le niveau le plus bas de la composante est placé à 0.")

    # Sauvegarder les résultats
    niveaux['composante'] = component_id
    fichier = f'energies_component_{component_id}.txt'
    sauvegarder_energies(niveaux, noms, fichier)
    print(f"Les énergies de la composante {component_id} ont été sauvegardées dans '{fichier}'.")

# Fermer la connexion à la base de données
conn.close()
