import pandas as pd
import sqlite3
import json
import os

from importation import inserer_transitions

# Nom du fichier JSON contenant les noms des nombres quantiques
QNAMES_FILE = 'Qnames.json'

def load_quantum_names():
    """Charge les noms des nombres quantiques depuis le fichier JSON."""
    if os.path.exists(QNAMES_FILE):
        try:
            with open(QNAMES_FILE, 'r') as f:
                data = json.load(f)
                print("Noms des nombres quantiques chargés depuis le fichier :", data['quantum_names'])
                return data['quantum_names']
        except (json.JSONDecodeError, KeyError):
            print("Erreur : Le fichier JSON est invalide ou corrompu.")
            return None
    else:
        print(f"Erreur : Le fichier '{QNAMES_FILE}' est introuvable.")
        return None

# Charger les noms des nombres quantiques depuis le fichier JSON
quantum_numbers_names = load_quantum_names()
if not quantum_numbers_names:
    exit(1)  # Arrêter le script si les noms ne peuvent pas être chargés

# Charger le fichier Excel
df = pd.read_excel('transitions.xlsx')

# Créer ou se connecter à la base de données SQLite
conn = sqlite3.connect('marvel.db')
cursor = conn.cursor()

# Créer la table dans la base de données SQLite avec la nouvelle structure
cursor.execute('''
    CREATE TABLE IF NOT EXISTS transitions (
        id INTEGER PRIMARY KEY,
        wavenumber REAL,
        uncertainty REAL,
        quantum_numbers_up TEXT,
        quantum_numbers_low TEXT,
        line_status INTEGER,
        src_status INTEGER,
        src TEXT
    )
''')

# Insertion des données dans la base SQLite (les transitions déjà présentes sont ignorées)
inserees, ignorees = inserer_transitions(cursor, df)

# Sauvegarder et fermer la connexion
conn.commit()
conn.close()

print(f"{inserees} transitions insérées, {ignorees} déjà présentes ignorées.")
