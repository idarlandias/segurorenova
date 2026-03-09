require('dotenv').config();
const express = require('express');
const cors = require('cors');
const { PrismaClient } = require('@prisma/client');
const path = require('path');
const multer = require('multer');
const pdfParse = require('pdf-parse');
const { GoogleGenerativeAI } = require('@google/generative-ai');

const prisma = new PrismaClient();
const app = express();
const PORT = process.env.PORT || 3131;

// Configuração do Multer para receber arquivos em memória
const upload = multer({ storage: multer.memoryStorage() });

// Inicializa a Inteligência Artificial
const genAI = new GoogleGenerativeAI(process.env.GEMINI_API_KEY);

app.use(cors());
app.use(express.json({ limit: '50mb' }));
app.use(express.static(path.join(__dirname)));

// ==========================================
//  ROTAS DA API (BACK-END)
// ==========================================

// Leitura inteligente de PDF
app.post('/api/upload-pdf', upload.single('pdf'), async (req, res) => {
  if (!req.file) return res.status(400).json({ error: 'Nenhum arquivo enviado.' });

  try {
    // 1. Extrair o texto do PDF
    const pdfData = await pdfParse(req.file.buffer);
    const textoBruto = pdfData.text;

    // 2. Usar o Gemini (IA) para encontrar os dados que importam
    const model = genAI.getGenerativeModel({ model: 'gemini-2.5-flash' });
    const prompt = `Você é um especialista em leitura de propostas e apólices de seguros brasileiros.
Analise o documento abaixo e extraia TODOS os dados disponíveis.

Retorne SOMENTE um JSON válido, sem markdown, sem blocos de código, sem comentários:

{
  "cliente": "NOME COMPLETO DO SEGURADO/PROPONENTE EM MAIÚSCULAS",
  "endereco": "ENDEREÇO COMPLETO: RUA, NÚMERO, COMPLEMENTO, BAIRRO, CIDADE-UF",
  "cep": "CEP NO FORMATO XXXXX-XXX",
  "telefone": "TELEFONE OU CELULAR COM DDD (ex: (11) 99999-9999)",
  "email": "E-MAIL DO SEGURADO",
  "seguradora": "NOME DA SEGURADORA (ex: PORTO SEGURO, AZUL, BRADESCO, ALLIANZ, TOKIO MARINE, LIBERTY, SUHAI, HDI, MAPFRE, ZURICH, ITAU, MITSUI)",
  "ramo": "RAMO: AUTOMOVEL, RESIDENCIA, VIDA, EMPRESARIAL, SEGURO VIAGEM, CONDOMINIO ou OUTROS",
  "vigenciaInicial": "DATA INICIAL DA VIGÊNCIA NO FORMATO YYYY-MM-DD",
  "vigenciaFinal": "DATA FINAL DA VIGÊNCIA NO FORMATO YYYY-MM-DD",
  "premioTotal": 0.00,
  "comissao": 0.00,
  "item": "DESCRIÇÃO GERAL DO ITEM SEGURADO (use apenas se não for veículo)",
  "placa": "PLACA DO VEÍCULO (formatos: ABC-1234 ou ABC1D23 — Mercosul)",
  "marca": "MARCA DO VEÍCULO EM MAIÚSCULAS (ex: FIAT, VOLKSWAGEN, TOYOTA, HONDA, CHEVROLET, RENAULT, HYUNDAI)",
  "modelo": "MODELO DO VEÍCULO EM MAIÚSCULAS (ex: ARGO, GOL, COROLLA, HRV, ONIX, SANDERO)",
  "anoVeiculo": "ANO FABRICAÇÃO/MODELO (ex: 2021/2022)",
  "chassi": "NÚMERO DO CHASSI/VIN COMPLETO (17 caracteres)",
  "renavam": "NÚMERO DO RENAVAM",
  "cor": "COR DO VEÍCULO EM MAIÚSCULAS (ex: BRANCO, PRATA, PRETO, CINZA)",
  "observacoes": "OUTRAS INFORMAÇÕES RELEVANTES NÃO CAPTURADAS ACIMA"
}

REGRAS OBRIGATÓRIAS:
- premioTotal e comissao devem ser NÚMEROS DECIMAIS (ex: 1540.50, 0.18) — NUNCA strings
- Se comissão aparecer como porcentagem (ex: 18%), converta para decimal (0.18)
- Campos não encontrados: use "" para strings e 0 para números
- Normalize nomes em MAIÚSCULAS
- Para seguro de AUTOMOVEL: extraia TODOS os campos de veículo (placa, marca, modelo, anoVeiculo, chassi, renavam, cor)
- Para seguro de RESIDENCIA/CONDOMINIO: coloque o endereço do imóvel em "item"
- Retorne APENAS o JSON, nada mais

Texto do documento:
"""
${textoBruto.substring(0, 20000)}
"""
`;

    const result = await model.generateContent(prompt);
    let respostaJSON = result.response.text();

    // Limpeza de segurança (caso a IA insira marcações markdown por engano)
    respostaJSON = respostaJSON.replace(/\`\`\`json/g, '').replace(/\`\`\`/g, '').trim();

    const dadosEstruturados = JSON.parse(respostaJSON);
    res.json(dadosEstruturados);

  } catch (error) {
    console.error('Erro na extração de PDF:', error);
    res.status(500).json({ error: 'Falha ao processar e ler o PDF da proposta.' });
  }
});

// 1. Listar todas as apólices
app.get('/api/policies', async (req, res) => {
  try {
    const policies = await prisma.apolice.findMany();
    res.json(policies);
  } catch (error) {
    console.error(error);
    res.status(500).json({ error: 'Erro ao buscar apólices' });
  }
});

// Helper: remove campos protegidos pelo Prisma (não devem estar no data)
function sanitize(body) {
  const { id: _id, createdAt, updatedAt, _isDup, ...clean } = body;
  return clean;
}

// 2. Criar nova apólice
app.post('/api/policies', async (req, res) => {
  try {
    const { id, ...rest } = req.body;
    const policy = await prisma.apolice.create({
      data: { ...(id ? { id } : {}), ...sanitize(rest) },
    });
    res.json(policy);
  } catch (error) {
    console.error(error);
    res.status(500).json({ error: 'Erro ao criar apólice' });
  }
});

// 3. Importar apólices em lote (para a planilha Excel)
app.post('/api/policies/import', async (req, res) => {
  try {
    const policies = req.body.map(p => {
      const { id, ...rest } = p;
      return { ...(id ? { id } : {}), ...sanitize(rest) };
    });
    const created = await prisma.apolice.createMany({
      data: policies,
    });
    res.json({ message: `${created.count} apólices importadas com sucesso.`, count: created.count });
  } catch (error) {
    console.error(error);
    res.status(500).json({ error: 'Erro ao importar apólices em lote' });
  }
});

// 4. Atualizar apólice existente
app.put('/api/policies/:id', async (req, res) => {
  try {
    const { id } = req.params;
    const policy = await prisma.apolice.update({
      where: { id },
      data: sanitize(req.body),
    });
    res.json(policy);
  } catch (error) {
    console.error(error);
    res.status(500).json({ error: 'Erro ao atualizar apólice' });
  }
});

// 5. Deletar apólice
app.delete('/api/policies/:id', async (req, res) => {
  try {
    const { id } = req.params;
    await prisma.apolice.delete({
      where: { id },
    });
    res.json({ message: 'Apólice deletada' });
  } catch (error) {
    console.error(error);
    res.status(500).json({ error: 'Erro ao deletar apólice' });
  }
});

// ==========================================
//  ROTAS DE CLIENTES
// ==========================================

function sanitizeCliente(body) {
  const { id: _id, createdAt, updatedAt, ...clean } = body;
  return clean;
}

// Listar todos os clientes
app.get('/api/clients', async (req, res) => {
  try {
    const clients = await prisma.cliente.findMany({ orderBy: { nome: 'asc' } });
    res.json(clients);
  } catch (error) {
    console.error(error);
    res.status(500).json({ error: 'Erro ao buscar clientes' });
  }
});

// Criar novo cliente individual
app.post('/api/clients', async (req, res) => {
  try {
    const client = await prisma.cliente.create({
      data: { ...sanitizeCliente(req.body), updatedAt: new Date() }
    });
    res.json(client);
  } catch (error) {
    console.error(error);
    res.status(500).json({ error: 'Erro ao criar cliente' });
  }
});

// Importar clientes em lote — MERGE: adiciona novos, mantém existentes (não apaga nada)
app.post('/api/clients/import', async (req, res) => {
  try {
    const incoming = req.body.map(c => {
      const { id, ...rest } = c;
      return { ...sanitizeCliente(rest), updatedAt: new Date() };
    });

    // Busca todos os nomes já existentes no banco
    const existing = await prisma.cliente.findMany({ select: { nome: true } });
    const existingNames = new Set(existing.map(c => c.nome));

    // Adiciona apenas os clientes com nome novo (não apaga os manuais)
    const toCreate = incoming.filter(c => c.nome && !existingNames.has(c.nome));

    if (toCreate.length > 0) {
      await prisma.cliente.createMany({ data: toCreate });
    }

    const total = await prisma.cliente.count();
    res.json({
      message: `${toCreate.length} clientes adicionados (${incoming.length - toCreate.length} já existiam). Total: ${total}.`,
      count: total,
      created: toCreate.length,
      skipped: incoming.length - toCreate.length
    });
  } catch (error) {
    console.error(error);
    res.status(500).json({ error: 'Erro ao importar clientes em lote' });
  }
});

// Atualizar cliente
app.put('/api/clients/:id', async (req, res) => {
  try {
    const { id } = req.params;
    const client = await prisma.cliente.update({
      where: { id },
      data: sanitizeCliente(req.body),
    });
    res.json(client);
  } catch (error) {
    console.error(error);
    res.status(500).json({ error: 'Erro ao atualizar cliente' });
  }
});

// Deletar cliente
app.delete('/api/clients/:id', async (req, res) => {
  try {
    const { id } = req.params;
    await prisma.cliente.delete({ where: { id } });
    res.json({ message: 'Cliente deletado' });
  } catch (error) {
    console.error(error);
    res.status(500).json({ error: 'Erro ao deletar cliente' });
  }
});

// ==========================================
//  ROTA DO FRONT-END
// ==========================================
app.get('/', (req, res) => {
  res.sendFile(path.join(__dirname, 'index.html'));
});

// Iniciar o Servidor
app.listen(PORT, () => {
  console.log(`🚀 Servidor rodando em http://localhost:${PORT}`);
  console.log(`🗄️  Banco de dados conectado!`);
});
