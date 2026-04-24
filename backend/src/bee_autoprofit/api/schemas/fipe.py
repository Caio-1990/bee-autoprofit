from __future__ import annotations

from typing import Any

from typing import Self

from pydantic import BaseModel, model_validator


class FipeMarcaOut(BaseModel):
    nome: str
    valor: str


class FipeModeloOut(BaseModel):
    """
    Linha de ``/fipe/veiculos/...``.
    BrasilAPI: ``codigo`` pode ser o código FIPE.
    Parallelum: ``parallelum_model_id`` + ``GET /fipe/variantes/...`` (código FIPE após escolher ano).
    """

    codigo: str | None = None
    nome: str | None = None
    modelo: str | None = None
    parallelum_model_id: int | None = None

    @model_validator(mode="after")
    def normalize_modelo(self) -> Self:
        label = (self.modelo or self.nome or "").strip()
        object.__setattr__(self, "modelo", label)
        return self


class FipeTabelaReferenciaOut(BaseModel):
    codigo: int
    mes: str


class FipePrecoLinhaOut(BaseModel):
    """Espelha o objeto devolvido pela BrasilAPI em ``/fipe/preco/v1/{codigo}``."""

    valor: str
    marca: str
    modelo: str
    anoModelo: int
    combustivel: str | None = None
    codigoFipe: str
    mesReferencia: str | None = None
    tipoVeiculo: int | None = None
    siglaCombustivel: str | None = None
    dataConsulta: str | None = None


def fipe_rows_to_preco_out(rows: list[dict[str, Any]]) -> list[FipePrecoLinhaOut]:
    return [FipePrecoLinhaOut.model_validate(r) for r in rows]
