export type FipeTabela = { codigo: number; mes: string };

export type FipeMarca = { nome: string; valor: string };

export type FipeModeloRow = {
  codigo?: string | null;
  nome?: string | null;
  modelo: string;
  /** Presente com FIPE_PROVIDER=parallelum: id interno para GET /fipe/variantes/... */
  parallelum_model_id?: number | null;
};

export type FipePrecoLinha = {
  valor: string;
  marca: string;
  modelo: string;
  anoModelo: number;
  combustivel?: string | null;
  codigoFipe: string;
  mesReferencia?: string | null;
};
