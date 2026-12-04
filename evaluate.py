
def confusion_matrix(gold, prediksi):
    if len(gold) != len(prediksi):
        raise ValueError("Jumlah data tidak sama")

    TP = TN = FP = FN = 0

    for g, p in zip(gold, prediksi):
        if g not in (0, 1) or p not in (0, 1):
            raise ValueError("Label harus 0 atau 1")

        if g == 1 and p == 1:
            TP += 1
        elif g == 0 and p == 0:
            TN += 1
        elif g == 0 and p == 1:
            FP += 1
        elif g == 1 and p == 0:
            FN += 1

    return TP, TN, FP, FN


def hitung_metrik(TP, TN, FP, FN):
    total = TP + TN + FP + FN

    accuracy = (TP + TN) / total if total else 0

    precision = TP / (TP + FP) if TP + FP else 0

    recall = TP / (TP + FN) if TP + FN else 0

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0
    )

    return accuracy, precision, recall, f1


def evaluate(gold, prediksi):
    TP, TN, FP, FN = confusion_matrix(gold, prediksi)

    accuracy, precision, recall, f1 = hitung_metrik(
        TP, TN, FP, FN
    )

    return {
        "TP": TP,
        "TN": TN,
        "FP": FP,
        "FN": FN,
        "accuracy": accuracy,
        "precision": precision,
        "recall": recall,
        "f1": f1
    }


def analisis_kesalahan(df):
    return df[
        df["gold_valid"] != df["prediksi"]
    ].copy()
