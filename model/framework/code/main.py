import csv
import os
import sys

import joblib
import numpy as np
from rdkit import Chem

PATH = os.path.dirname(os.path.abspath(__file__))
sys.path.append(PATH)
from chemeleon_descriptor import CheMeleonFingerprint

checkpoints_dir = os.path.join(PATH, "../../checkpoints/")

infile = sys.argv[1]
outfile = sys.argv[2]

with open(infile, "r") as f:
    reader = csv.reader(f)
    next(reader)
    smiles = []
    for r in reader:
        smiles += [r[0] if r else ""]

# Only valid molecules are embedded; the others get an empty output
idxs = []
for i, smi in enumerate(smiles):
    mol = Chem.MolFromSmiles(smi)
    if mol is None or mol.GetNumAtoms() == 0:
        continue
    idxs += [i]
valid_smiles = [smiles[i] for i in idxs]

preds = [None] * len(smiles)
if valid_smiles:
    # Calculate CheMeleon embeddings
    chemeleon_fingerprint = CheMeleonFingerprint(
        os.path.join(checkpoints_dir, "chemeleon_mp.pt")
    )
    batch_size, count = 5000, 0
    X = []
    while count < len(valid_smiles):
        df = chemeleon_fingerprint(valid_smiles[count : count + batch_size])
        X.extend(df)
        count += batch_size
    X = np.array(X)

    # Load model
    mdl = joblib.load(os.path.join(checkpoints_dir, "RF_REG.joblib"))
    # One thread, so trees are summed in a fixed order and outputs are identical run to run
    mdl.n_jobs = 1
    for i, p in zip(idxs, mdl.predict(X)):
        preds[i] = p

# Print output
with open(outfile, "w") as f:
    writer = csv.writer(f)
    writer.writerow(["log10_permcoeff"])
    for r in preds:
        writer.writerow(["" if r is None else r])
