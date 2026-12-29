"""Résolution du système MARVEL (A^T W A) x = A^T W b, commune à choleski.py et choleski_1.py.

Les mesures ne donnent que des différences d'énergie : dans chaque composante connexe,
il faut fixer un niveau de référence, sinon la matrice est singulière.
"""
import json

import numpy as np
import pandas as pd
from scipy.linalg import cho_factor, cho_solve
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components


def resoudre(transitions, fondamental, ground_energy_status):
    """Calcule les énergies à partir de lignes (wavenumber, uncertainty, up, low).

    - ground_energy_status == 0 : l'état fondamental est fixé à 0 dans sa composante.
    - Composante sans état fondamental, ou ground_energy_status == 1 : le niveau le plus
      bas de la composante est placé à 0 ; les énergies sont alors relatives.

    Renvoie (niveaux, A, M) : le DataFrame des énergies, la matrice de design sans les
    colonnes de référence, et la matrice M = A^T W A.
    """
    b = np.array([t[0] for t in transitions], dtype=float)
    incertitudes = np.array([t[1] for t in transitions], dtype=float)
    if not np.all(incertitudes > 0):
        raise ValueError("Toutes les incertitudes doivent être strictement positives.")
    W = diags(1 / incertitudes ** 2)

    # Numéroter les niveaux et construire la matrice de design complète
    numeros = {}
    lignes, colonnes, valeurs = [], [], []
    for i, (_, _, up, low) in enumerate(transitions):
        for texte, signe in ((up, 1), (low, -1)):
            niveau = tuple(json.loads(texte))
            lignes.append(i)
            colonnes.append(numeros.setdefault(niveau, len(numeros)))
            valeurs.append(signe)
    n = len(numeros)
    A_complete = coo_matrix((valeurs, (lignes, colonnes)), shape=(len(transitions), n)).tocsr()

    # Choisir un niveau de référence par composante connexe
    nb_composantes, composante = connected_components(abs(A_complete).T @ abs(A_complete), directed=False)
    references = [int(np.flatnonzero(composante == c)[0]) for c in range(nb_composantes)]
    composante_fondamental = None
    if ground_energy_status == 0 and fondamental in numeros:
        composante_fondamental = composante[numeros[fondamental]]
        references[composante_fondamental] = numeros[fondamental]

    # Retirer les colonnes de référence (énergie nulle) et résoudre par Cholesky
    inconnues = np.setdiff1d(np.arange(n), references)
    A = A_complete[:, inconnues]
    M = (A.T @ W @ A).toarray()
    y = A.T @ W @ b
    energies = np.zeros(n)
    energies[inconnues] = cho_solve(cho_factor(M), y)

    # Énergies relatives : placer le niveau le plus bas à 0
    for c in range(nb_composantes):
        if c != composante_fondamental:
            energies[composante == c] -= energies[composante == c].min()

    niveaux = pd.DataFrame({
        'niveau': list(numeros),
        'energie': energies,
        'composante': composante + 1,
        'relative': [c != composante_fondamental for c in composante],
    })
    return niveaux, A, M


def sauvegarder_energies(niveaux, noms, fichier):
    """Écrit les énergies triées, avec les nombres quantiques de chaque niveau (tabulations)."""
    qn = pd.DataFrame(niveaux['niveau'].tolist(), index=niveaux.index)
    qn.columns = noms if len(noms) == qn.shape[1] else [f'q{i + 1}' for i in range(qn.shape[1])]
    table = qn.assign(
        energie=niveaux['energie'],
        composante=niveaux['composante'],
        reference=niveaux['relative'].map({True: 'relative', False: 'fondamental'}),
    )
    table.sort_values(['composante', 'energie']).to_csv(fichier, sep='\t', index=False, float_format='%.6f')
