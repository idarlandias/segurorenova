# 🛡️ SeguroRenova — Gestão de Renovações de Seguros

> Sistema PWA completo para corretoras de seguros gerenciarem renovações de apólices, com importação de planilhas, dashboard analítico, workflow de status e notificações inteligentes.

---

## 📸 Preview

<!-- Adicione capturas de tela aqui futuramente -->

## 🚀 Funcionalidades

- **📊 Dashboard analítico** — Cards de KPIs, gráficos por seguradora e ramo, lista de urgências
- **📥 Importação de Excel** — Drag & drop de planilhas `.xlsx` com detecção automática de duplicatas
- **📋 Gestão completa de apólices** — Busca, filtros múltiplos, ordenação e paginação
- **🔄 Workflow de status** — `Calculado → Transmitido → Emitido` (ou `Cancelado`)
- **🔔 Notificações inteligentes** — Alertas automáticos 15, 5 e 1 dia antes do vencimento
- **✏️ CRUD completo** — Adicionar, editar e excluir apólices
- **📤 Exportar CSV** — Com encoding BOM para compatibilidade com Excel brasileiro
- **📱 PWA instalável** — Funciona offline, instalável como app no desktop e mobile
- **🤖 IA para Cotação** — Integração com Gemini AI para análise e sugestão de cotações

## 🛠️ Tecnologias

### Frontend
![HTML5](https://img.shields.io/badge/HTML5-E34F26?style=flat&logo=html5&logoColor=white)
![CSS3](https://img.shields.io/badge/CSS3-1572B6?style=flat&logo=css3&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=flat&logo=javascript&logoColor=black)
![Bootstrap](https://img.shields.io/badge/Bootstrap_5-7952B3?style=flat&logo=bootstrap&logoColor=white)
![PWA](https://img.shields.io/badge/PWA-5A0FC8?style=flat&logo=pwa&logoColor=white)

### Backend
![Node.js](https://img.shields.io/badge/Node.js-339933?style=flat&logo=nodedotjs&logoColor=white)
![Express](https://img.shields.io/badge/Express-000000?style=flat&logo=express&logoColor=white)
![Prisma](https://img.shields.io/badge/Prisma-2D3748?style=flat&logo=prisma&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat&logo=sqlite&logoColor=white)

### IA & Integrações
![Google Gemini](https://img.shields.io/badge/Google_Gemini-4285F4?style=flat&logo=google&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white)

## 📦 Estrutura do Projeto

```
segurorenova/
├── index.html              # App PWA principal (auto-contido)
├── sw.js                   # Service Worker (cache + notificações push)
├── manifest.json           # PWA manifest
├── server.js               # API backend Node.js/Express
├── prisma/
│   └── schema.prisma       # Schema do banco de dados
├── skill_cotacao_seguros.py # Skill de IA para cotação (Gemini)
└── package.json
```

## ⚙️ Como Executar

### Pré-requisitos
- Node.js 18+
- Python 3.10+ (opcional, para skills de IA)

### Instalação

```bash
# Clone o repositório
git clone https://github.com/idarlandias/segurorenova.git
cd segurorenova

# Instale as dependências
npm install

# Configure as variáveis de ambiente
cp .env.example .env
# Edite o .env com suas credenciais

# Execute as migrations do banco
npx prisma migrate dev

# Inicie o servidor
npm start
```

O app estará disponível em `http://localhost:3131`

### Apenas o Frontend (PWA estático)

Abra o `index.html` diretamente no navegador — funciona sem backend para as funcionalidades básicas de gestão local.

## 📋 Estrutura da Planilha de Importação

O sistema importa planilhas `.xlsx` com a aba **ANALITICO** contendo as colunas:

| Coluna | Descrição |
|---|---|
| VIGENCIA FINAL | Data de vencimento da apólice |
| CLIENTE | Nome do segurado |
| SEGURADORA | Ex: BRADESCO, PORTO SEGURO, ALLIANZ... |
| RAMO | Ex: AUTOMOVEL, RESIDENCIA, CONDOMINIO... |
| PREMIO TOTAL | Valor do prêmio (R$) |
| COMISSAO | Percentual de comissão |
| OBSERVACOES | Notas adicionais |

## 🎯 Regras de Negócio

- **Vigência** calculada automaticamente: `data_inicio = data_fim - 365 dias`
- **Urgência** por dias restantes: Vencida (<0) → Crítica (1) → Urgente (≤5) → Atenção (≤15) → Normal
- **Notificações** não enviadas para apólices com status `Emitido` ou `Cancelado`
- **Dados persistidos** em localStorage (modo offline) e SQLite (modo servidor)

## 🤝 Contribuindo

Contribuições são bem-vindas! Abra uma _issue_ ou envie um _pull request_.

## 📄 Licença

MIT © [Idarlan Dias](https://github.com/idarlandias)
