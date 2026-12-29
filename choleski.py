import sqlite3
import json
import pandas as pd
import numpy as np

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

# Lire toutes les transitions
conn = sqlite3.connect('marvel.db')
transitions = conn.execute('''
    SELECT wavenumber, uncertainty, quantum_numbers_up, quantum_numbers_low
    FROM transitions
    ORDER BY id
''').fetchall()
conn.close()

# Résoudre le système pour tout le réseau (un niveau de référence par composante connexe)
niveaux, A, M = resoudre(transitions, fondamental, ground_energy_status)
print(f"Taille de la matrice A : {A.shape}")
print("Résolution du système linéaire réussie.")
if niveaux['relative'].any():
    print("⚠️ Certaines composantes ont des énergies relatives (colonne 'reference' du résultat).")

# Enregistrer la matrice de design (représentations COO et CSR) dans des fichiers Excel
for matrice, fichier in ((A.tocoo(), 'matrice_design_coo.xlsx'), (A.tocsr().tocoo(), 'matrice_design_csr.xlsx')):
    pd.DataFrame({
        'Ligne': matrice.row,
        'Colonne': matrice.col,
        'Valeur': matrice.data
    }).to_excel(fichier, index=False)
    print(f"La matrice de design a été enregistrée dans '{fichier}'.")

# Sauvegarder wavenumbers et weights dans le même fichier
wavenumbers = np.array([t[0] for t in transitions])
weights = 1 / np.array([t[1] for t in transitions]) ** 2
np.savetxt('wavenumbers_and_weights.txt', np.column_stack((wavenumbers, weights)),
           fmt='%.8f', header='wavenumber weight', comments='')
print("Les tableaux wavenumber et weight ont été sauvegardés dans 'wavenumbers_and_weights.txt'.")

# Enregistrer M dans un fichier Excel
pd.DataFrame(M).to_excel('matrice_M.xlsx', index=False)
print("La matrice M a été enregistrée dans 'matrice_M.xlsx'.")

# Sauvegarder les résultats
sauvegarder_energies(niveaux, noms, 'energies.txt')
print("Les énergies calculées ont été sauvegardées dans 'energies.txt'.")
