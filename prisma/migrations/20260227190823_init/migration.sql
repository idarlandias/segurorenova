-- CreateTable
CREATE TABLE "Apolice" (
    "id" TEXT NOT NULL PRIMARY KEY,
    "cliente" TEXT NOT NULL,
    "seguradora" TEXT NOT NULL,
    "ramo" TEXT NOT NULL,
    "vigenciaFinal" TEXT NOT NULL,
    "vigenciaInicial" TEXT NOT NULL,
    "premioTotal" REAL NOT NULL,
    "comissao" REAL NOT NULL,
    "item" TEXT,
    "vendedor" TEXT,
    "observacoes" TEXT,
    "status" TEXT NOT NULL DEFAULT 'pendente',
    "createdAt" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" DATETIME NOT NULL
);
