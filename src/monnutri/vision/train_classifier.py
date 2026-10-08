"""Affine un classifieur d'images compact pour les plats (M1). A LANCER SUR TA MACHINE (GPU conseille).

NON EXECUTE dans l'environnement de redaction (pas de photos, pas de poids pre-entraines accessibles) :
a valider sur un premier petit jeu avant tout entrainement long.

Structure attendue des donnees (ImageFolder) :
    data/photos/train/<dish_id>/*.jpg
    data/photos/val/<dish_id>/*.jpg
    data/photos/test/<dish_id>/*.jpg      # JAMAIS utilise pour entrainer ou regler quoi que ce soit
Ajouter un dossier `unknown/` (non-nourriture, plats absents) pour apprendre le refus.

Usage :
    python -m monnutri.vision.train_classifier --data data/photos --out models/m1 --epochs 8
Sortie : models/m1/model.pt, classes.json, test_predictions.csv (format eval_scan.py).
Prerequis : pip install torch torchvision
"""
from __future__ import annotations

import argparse
import csv
import json
import time
from pathlib import Path


def main() -> None:
    import torch
    from torch import nn
    from torch.utils.data import DataLoader
    from torchvision import datasets, models, transforms

    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--epochs", type=int, default=8)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--size", type=int, default=224)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()

    torch.manual_seed(a.seed)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    norm = transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
    train_tf = transforms.Compose([
        transforms.RandomResizedCrop(a.size, scale=(0.6, 1.0)), transforms.RandomHorizontalFlip(),
        transforms.ColorJitter(0.3, 0.3, 0.3), transforms.ToTensor(), norm])  # lumieres variees
    eval_tf = transforms.Compose([transforms.Resize(int(a.size * 1.15)), transforms.CenterCrop(a.size),
                                  transforms.ToTensor(), norm])
    root = Path(a.data)
    ds = {s: datasets.ImageFolder(root / s, train_tf if s == "train" else eval_tf) for s in ("train", "val", "test")}
    classes = ds["train"].classes
    assert ds["val"].classes == classes and ds["test"].classes == classes, "classes differentes entre splits"
    (out / "classes.json").write_text(json.dumps(classes, ensure_ascii=False, indent=1), encoding="utf-8")
    dl = {s: DataLoader(d, batch_size=a.batch, shuffle=(s == "train"), num_workers=2) for s, d in ds.items()}

    model = models.mobilenet_v3_small(weights="DEFAULT")  # pre-entraine ; telecharge sur ta machine
    model.classifier[-1] = nn.Linear(model.classifier[-1].in_features, len(classes))
    model.to(device)
    for p in model.features.parameters():  # etape 1 : on n'entraine d'abord que la tete
        p.requires_grad = False
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=a.lr)
    loss_fn = nn.CrossEntropyLoss(label_smoothing=0.1)

    def run_epoch(split: str, train: bool) -> float:
        model.train(train)
        correct = n = 0
        with torch.set_grad_enabled(train):
            for x, y in dl[split]:
                x, y = x.to(device), y.to(device)
                logits = model(x)
                if train:
                    opt.zero_grad(); loss_fn(logits, y).backward(); opt.step()
                correct += (logits.argmax(1) == y).sum().item(); n += len(y)
        return correct / max(1, n)

    best = 0.0
    for epoch in range(a.epochs):
        if epoch == a.epochs // 2:  # etape 2 : on debloque tout le reseau, pas plus bas
            for p in model.features.parameters():
                p.requires_grad = True
            opt = torch.optim.AdamW(model.parameters(), lr=a.lr / 10)
        tr, va = run_epoch("train", True), run_epoch("val", False)
        print(f"epoch {epoch + 1}/{a.epochs} train_acc={tr:.3f} val_acc={va:.3f}")
        if va > best:
            best = va
            torch.save(model.state_dict(), out / "model.pt")

    # Evaluation finale sur le jeu de TEST, au format de eval_scan.py
    model.load_state_dict(torch.load(out / "model.pt", map_location=device))
    model.eval()
    with open(out / "test_predictions.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["photo_id", "dish_id_truth", "difficulty", "dish_id_pred_top1", "dish_id_pred_top3",
                    "mass_truth_g", "mass_pred_g", "f1_truth", "f1_pred", "confidence", "latency_ms", "cost", "error_flag"])
        idx = 0
        with torch.no_grad():
            for x, y in dl["test"]:
                t0 = time.perf_counter()
                probs = torch.softmax(model(x.to(device)), 1).cpu()
                ms = (time.perf_counter() - t0) * 1000 / len(y)
                top = probs.topk(min(3, len(classes)), dim=1)
                for j in range(len(y)):
                    path = ds["test"].samples[idx][0]; idx += 1
                    names = [classes[i] for i in top.indices[j].tolist()]
                    truth = classes[y[j].item()]
                    pred = "unknown" if names[0] == "unknown" else names[0]
                    w.writerow([path, "__unknown__" if truth == "unknown" else truth, "", pred, "|".join(names),
                                "", "", "", "", f"{top.values[j][0].item():.4f}", f"{ms:.1f}", "0", ""])
    print("meilleure val_acc:", best, "-> predictions de test ecrites (a analyser avec eval_scan.py)")


if __name__ == "__main__":
    main()
