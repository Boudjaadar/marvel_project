"""Insertion des transitions dans la base, commune à sq.py et app.py."""
import json

import pandas as pd

COLONNES = ('wavenumber', 'uncertainty', 'quantum_numbers_up', 'quantum_numbers_low',
            'line_status', 'src_status', 'src')


def convert_to_json(quantum_numbers_str):
    """Convertit une chaîne de nombres quantiques ("0 0 1") en liste JSON ("[0, 0, 1]")."""
    if not quantum_numbers_str or pd.isna(quantum_numbers_str):
        return json.dumps([])
    try:
        return json.dumps(list(map(int, quantum_numbers_str.split())))
    except ValueError:
        print(f"Erreur : Impossible de convertir '{quantum_numbers_str}' en nombres quantiques.")
        return json.dumps([])


def inserer_transitions(cursor, df):
    """Insère les transitions du DataFrame en ignorant celles déjà présentes à l'identique.

    Deux mesures d'une même transition (nombre d'onde, incertitude ou source différents)
    sont conservées toutes les deux. Renvoie (nombre inséré, nombre ignoré).
    """
    # IS (et non =) pour que deux valeurs NULL soient considérées comme égales
    condition = ' AND '.join(f'{colonne} IS ?' for colonne in COLONNES)
    inserees = ignorees = 0

    for _, row in df.iterrows():
        valeurs = (
            row['wavenumber'],
            row.get('uncertainty', 0.0),
            convert_to_json(row.get('quantum_numbers_up', '')),
            convert_to_json(row.get('quantum_numbers_low', '')),
            row.get('line_status', 0),
            row.get('src_status', 0),
            row.get('src', ''),
        )
        if cursor.execute(f'SELECT 1 FROM transitions WHERE {condition}', valeurs).fetchone():
            ignorees += 1
            continue

        # Si la colonne 'id' est absente, id vaut None et SQLite le génère
        cursor.execute(
            f"INSERT INTO transitions (id, {', '.join(COLONNES)}) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (row.get('id'), *valeurs))
        inserees += 1

    return inserees, ignorees
