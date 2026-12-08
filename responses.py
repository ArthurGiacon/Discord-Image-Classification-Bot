"""Portuguese response formatting for the Discord image classifier."""
from __future__ import annotations

from typing import Any


def format_answer(result: dict[str, Any], user_request: str = "") -> str:
    """Turn zero-shot model output into a cautious, readable Portuguese answer."""
    objects = result.get("objects", [])
    if not objects:
        return (
            "Não consegui comparar essa imagem com as categorias disponíveis. "
            "Tente enviar uma foto mais nítida, com o assunto principal visível."
        )

    item = objects[0]
    predictions = item.get("top_predictions", [])
    guess = str(item.get("guess_label", item.get("label", "não identificado")))
    group = str(item.get("group", "categoria geral"))

    if result.get("status") == "uncertain" or not item.get("confident", False):
        alternatives = ", ".join(str(candidate.get("label", "?")) for candidate in predictions[:3])
        return (
            "Não consegui chegar a uma identificação segura. "
            f"A imagem parece ter mais semelhança com **{guess}** (grupo: {group}).\n"
            f"Outras possibilidades: {alternatives or 'não disponíveis'}.\n\n"
            "Isso é uma comparação feita por IA, não uma certeza. Uma foto mais próxima e bem iluminada pode ajudar."
        )

    answer = f"A melhor identificação para esta imagem é **{guess}** (grupo: {group})."
    if len(predictions) > 1:
        alternatives = ", ".join(str(candidate["label"]) for candidate in predictions[1:3])
        answer += f"\nOutras possibilidades consideradas: {alternatives}."
    answer += (
        "\n\nA análise compara a imagem com as categorias configuradas no projeto. "
        "A pontuação de similaridade não é uma probabilidade nem uma garantia de acerto."
    )
    return answer
