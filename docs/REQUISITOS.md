# Documento de Análise de Requisitos — Mapa de Pequenos Grupos (Boa Vista/RR)

| Campo | Valor |
|---|---|
| Projeto | **Mapa de PGs BV** (nome provisório) |
| Versão do documento | 1.0 — 06/12/2026 |
| Escopo geográfico | Somente a área urbana de Boa Vista/RR |
| Objetivo deste documento | Servir de fonte única de verdade para a construção do MVP com o Claude Code |
| Documentos relacionados | `docs/UML.md` (diagramas), `CLAUDE.md` (instruções para o agente) |

---

## 0. Resumo executivo

O sistema é um **localizador público de Pequenos Grupos (PGs)** no mesmo espírito do localizador de igrejas adventistas (`igrejas.adventistas.org`), mas com uma diferença fundamental: **igrejas são locais públicos; PGs acontecem, na maioria das vezes, na casa de alguém.** Isso muda tudo no desenho do produto.

As cinco decisões centrais do MVP:

1. **Cadastro fechado (somente por convite).** Ninguém se cadastra sozinho. A coordenação convida os administradores de igreja, e estes convidam os líderes de PG. Isso resolve o problema de reuniões falsas pela raiz.
2. **Aprovação antes de publicar.** Todo PG novo (ou com endereço alterado) fica *pendente* até um administrador da igreja aprovar.
3. **Localização aproximada no mapa público.** O mapa mostra uma **área aproximada (círculo de ~500 m)**, nunca o endereço exato da casa. O endereço só é passado pelo líder, diretamente, a quem pediu para participar.
4. **"Quero participar" no lugar de contato público.** O visitante deixa nome + um contato; o líder recebe a solicitação no painel e entra em contato. Telefone e endereço do líder nunca ficam públicos.
5. **Revalidação periódica.** Se o líder não confirmar que o PG continua ativo a cada 90 dias, o PG sai do mapa sozinho. Isso evita o mapa ficar cheio de grupos que já acabaram.

Como participar de um PG revela **convicção religiosa**, que é **dado pessoal sensível** na LGPD (art. 5º, II), o sistema coleta o mínimo possível, pede consentimento específico e apaga as solicitações dos visitantes automaticamente.

---

## 1. Contexto e problema

- Na Igreja Adventista, os Pequenos Grupos são células que se reúnem de forma mais íntima, geralmente em casas, durante a semana.
- Hoje, quem quer participar de um PG em Boa Vista depende de saber "de boca" onde existe um. Visitantes e pessoas novas na cidade não têm como encontrar um PG perto de casa.
- Já existe um localizador oficial para **igrejas**, mas não para **PGs**.
- **Restrição do autor:** não deve ser uma rede social. Não pode ser possível qualquer pessoa cadastrar reuniões, para evitar reuniões falsas e exposição de pessoas.

### 1.1 Objetivo do MVP
Permitir que qualquer pessoa em Boa Vista **encontre um PG perto dela e peça para participar**, e que líderes **verificados** mantenham seus PGs atualizados com o menor esforço possível.

### 1.2 Indicadores de sucesso (sugestão)
- % de PGs publicados com revalidação em dia (meta: ≥ 90%).
- Tempo médio entre "Quero participar" e o líder marcar como "contatado" (meta: ≤ 72 h).
- Nº de reportes de PG falso/inexistente (meta: tende a zero).

---

## 2. Análise comparativa

> **Observação:** o site `igrejas.adventistas.org` não carregou no ambiente de análise (é uma aplicação em JavaScript). A comparação abaixo usa o padrão conhecido do localizador oficial e do app "Encontre uma Igreja" da IASD, que localiza a igreja adventista mais próxima na América do Sul, além de documentação pública de sistemas similares.

| Solução | O que faz bem | O que não serve para PGs / lição |
|---|---|---|
| **Localizador de igrejas IASD** (`igrejas.adventistas.org` / app "Encontre uma Igreja") | Busca por localização, mapa com marcadores, ficha com endereço e horários. Simples e direto. | Mostra **endereço exato** — correto para templos, **perigoso para casas**. Dados mantidos de forma centralizada. |
| **Subsplash — Group Finder** | Visitante navega pelos grupos **sem criar conta**; botão **"Request to Join"**; líderes podem **esconder grupos** do público. | Lição: o padrão "pedir para entrar" é o ideal; nem todo grupo precisa ser público. |
| **TouchPoint — Small Group Finder** | Lista de grupos com filtros e mapa opcional com pinos; dados vêm do sistema da igreja, sem redigitar. | Lição: o mapa é um complemento da lista; a lista com filtros é igualmente importante (acessibilidade). |
| **Planning Center Groups** | Finder limpo, incorporável e mobile; app do líder para presença e comunicação. | Pago e voltado aos EUA. Lição: o líder precisa de uma tela simples no celular. |
| **Rock RMS** (código aberto) | Gestão completa de igreja, finder customizável. | Pesado demais (exige equipe técnica, stack .NET). Lição: para um MVP, focar só no localizador. |
| **ChurchTools** | Mapeia a estrutura da igreja (hierarquia de grupos) com foco em segurança de dados. | Lição: a hierarquia **coordenação → igreja → PG** deve existir no modelo de dados. |
| **Meetup / redes sociais** | Qualquer um cria grupos e eventos. | **É exatamente o modelo a evitar**: cadastro aberto gera spam e eventos falsos. |

### 2.1 Conclusões da análise
1. **Encontrar** (público) e **cadastrar** (restrito) são dois produtos diferentes no mesmo sistema. Precisam de superfícies separadas.
2. O padrão vencedor do mercado é **"navegar sem conta + pedir para entrar"**, não "ver telefone/endereço e ir".
3. Nenhuma solução analisada trata a **privacidade do endereço residencial** como requisito central. Este é o diferencial do projeto.
4. A **lista com filtros** deve existir junto com o mapa (acessibilidade e celulares fracos).
5. A **confiança** vem da cadeia de convites e aprovação, não de moderação depois do problema.

---

## 3. Decisões de produto (registro de decisões)

| ID | Decisão | Motivo |
|---|---|---|
| D1 | Cadastro **somente por convite**, com link de uso único e validade de 72 h | Evita contas falsas e reuniões falsas |
| D2 | Hierarquia de 3 níveis: **Coordenação → Igreja → Líder de PG** | Cada nível valida o nível de baixo |
| D3 | PG novo ou com local alterado entra como **Pendente**; publica só após aprovação do admin da igreja | Dupla checagem humana |
| D4 | Mapa público mostra **área aproximada** (centro de uma célula de 500 m × 500 m), nunca o ponto exato | Protege a casa do anfitrião |
| D5 | Visitante usa **"Quero participar"**; o endereço é passado pelo líder, fora do sistema | Minimização de dados e segurança |
| D6 | **Revalidação a cada 90 dias**; sem revalidação, o PG expira e sai do mapa | Mantém o mapa confiável |
| D7 | **"Perto de mim"** calcula a distância **no navegador**; a localização do visitante nunca vai ao servidor | LGPD: zero coleta de localização do visitante |
| D8 | Sem contas para visitantes, sem comentários, sem curtidas, sem chat | Não é rede social |
| D9 | Igrejas (templos) aparecem com endereço exato | São locais públicos |
| D10 | Escopo limitado à área urbana de Boa Vista, validado por polígono | Foco e prevenção de cadastros fora da área |

---

## 4. Atores e perfis de acesso

| Perfil | Quem é | Como entra |
|---|---|---|
| **Visitante** | Qualquer pessoa na internet | Sem login |
| **Líder de PG** | Responsável por um ou mais PGs | Convite do Admin de Igreja |
| **Admin de Igreja** | Coordenador(a) de PGs da igreja local ou pastor | Convite da Coordenação |
| **Coordenação** (superadmin) | Coordenação regional de PGs / gestor do sistema | Criado via linha de comando na implantação |

### 4.1 Matriz de permissões (RBAC)

| Ação | Visitante | Líder | Admin Igreja | Coordenação |
|---|:-:|:-:|:-:|:-:|
| Ver mapa/lista de PGs publicados (dados públicos) | ✅ | ✅ | ✅ | ✅ |
| Enviar "Quero participar" | ✅ | — | — | — |
| Reportar problema em um PG | ✅ | ✅ | ✅ | ✅ |
| Criar/editar **os próprios** PGs | — | ✅ | — | — |
| Ver endereço exato do PG | — | só os seus | só da sua igreja | ✅ |
| Ver solicitações de participação | — | só dos seus PGs | só contagem/status | só contagem/status |
| Aprovar/rejeitar PG | — | — | só da sua igreja | ✅ |
| Pausar/arquivar PG | — | os seus | da sua igreja | ✅ |
| Transferir PG para outro líder | — | — | da sua igreja | ✅ |
| Convidar líder | — | — | para a sua igreja | ✅ |
| Convidar Admin de Igreja | — | — | — | ✅ |
| Cadastrar/editar igrejas | — | — | dados da sua igreja | ✅ |
| Tratar reportes | — | — | da sua igreja | ✅ |
| Ver log de auditoria | — | — | da sua igreja | ✅ |
| Painel de indicadores (só agregados) | — | — | da sua igreja | ✅ |
| Desativar usuário | — | — | líderes da sua igreja | ✅ |

**Regra de ouro:** o Admin de Igreja **não vê** nome/contato dos visitantes. Só o líder do PG vê. Isso aplica o princípio da necessidade (LGPD art. 6º, III) e o menor privilégio (NIST).

---

## 5. Requisitos funcionais

Prioridade: **M** = MVP obrigatório · **D** = desejável no MVP · **F** = futuro (pós-MVP).

### 5.1 Área pública

| ID | Requisito | Prior. |
|---|---|:-:|
| RF-01 | Exibir mapa de Boa Vista com camadas: **Igrejas** (marcador no endereço exato) e **PGs** (círculo de área aproximada). | M |
| RF-02 | Exibir **lista** de PGs sincronizada com o mapa e com os filtros (alternativa acessível ao mapa). | M |
| RF-03 | Filtros: dia da semana, turno (manhã/tarde/noite), público-alvo, igreja vinculada, bairro, "aceita crianças", "acessível a cadeirantes". | M |
| RF-04 | Botão **"Perto de mim"**: usa a geolocalização do navegador e ordena por distância **no próprio navegador**. Nada é enviado ao servidor. | M |
| RF-05 | Busca por nome de bairro (autocompletar com a lista de bairros cadastrados). | M |
| RF-06 | Ficha do PG: nome, descrição curta, público-alvo, dia/horário, frequência, igreja vinculada, bairro, indicadores (crianças, acessibilidade) e botão **"Quero participar"**. **Não exibe** endereço, telefone, e-mail nem nome completo do líder (no máximo o primeiro nome, se o líder autorizar). | M |
| RF-07 | Formulário **"Quero participar"**: nome (obrigatório), um meio de contato (WhatsApp **ou** e-mail), mensagem opcional (até 300 caracteres), caixa de consentimento específica (não pré-marcada) com link para a Política de Privacidade. | M |
| RF-08 | Proteção do formulário contra robôs: campo *honeypot*, limite de envios por IP, tempo mínimo de preenchimento. Sem CAPTCHA de terceiros. | M |
| RF-09 | Botão **"Reportar problema"** em cada PG (motivos: não existe mais, informação errada, conteúdo inadequado, outro). Não exige dados pessoais. | M |
| RF-10 | Páginas: Sobre, **Política de Privacidade**, Termos de Uso, **Canal do Titular** (exercício de direitos LGPD). | M |
| RF-11 | URL compartilhável de cada PG (`/pg/<slug>`) e de filtros (parâmetros na URL). | D |
| RF-12 | Funcionamento como PWA (instalável, cache das páginas estáticas). | F |

### 5.2 Contas e acesso

| ID | Requisito | Prior. |
|---|---|:-:|
| RF-20 | Criar conta **somente via convite**: link com token aleatório (≥ 128 bits), uso único, validade de 72 h, vinculado a e-mail, papel e igreja. | M |
| RF-21 | Ao aceitar o convite: definir senha, aceitar Termos e registrar consentimento (com versão do texto e data/hora). | M |
| RF-22 | Login por e-mail + senha. **MFA (TOTP) obrigatório** para Admin de Igreja e Coordenação; opcional (recomendado) para Líder. | M |
| RF-23 | Recuperação de senha por e-mail com token de uso único (validade de 1 h). Mensagens genéricas ("se o e-mail existir, enviaremos..."). | M |
| RF-24 | Encerrar sessão em todos os dispositivos; listar últimos acessos do próprio usuário. | D |
| RF-25 | Reenviar ou revogar convite pendente. | M |
| RF-26 | Desativar usuário (não apagar de imediato): os PGs dele são despublicados e ficam aguardando transferência. | M |

### 5.3 Painel do Líder

| ID | Requisito | Prior. |
|---|---|:-:|
| RF-30 | Listar os próprios PGs com status (Rascunho, Pendente, Publicado, Pausado, Expirado, Rejeitado, Arquivado). | M |
| RF-31 | Criar/editar PG: nome, descrição (≤ 500 caracteres), público-alvo, dia da semana, horário, duração, frequência (semanal/quinzenal), igreja (fixa = igreja do líder), endereço (texto), **ponto no mapa** (o líder clica/arrasta o marcador), aceita crianças, acessibilidade, "aceitando novos participantes". | M |
| RF-32 | Validar que o ponto está **dentro da área urbana de Boa Vista**; atribuir o bairro automaticamente pelo polígono (ou deixar o líder escolher, se não houver polígonos). | M |
| RF-33 | Enviar para aprovação. Alterar endereço/ponto de um PG publicado o devolve a **Pendente**. Alterar só horário/descrição **não** exige nova aprovação, mas fica no log. | M |
| RF-34 | Caixa de **solicitações de participação**: ver nome, contato e mensagem; botão "Abrir WhatsApp" (link `wa.me`, sem API); marcar como Contatada / Encerrada. | M |
| RF-35 | **Revalidar** PG com 1 clique ("Sim, continua acontecendo"). Lembretes por e-mail aos 75, 85 e 90 dias. | M |
| RF-36 | **Pausar** PG (férias, recesso) com data opcional de retorno; some do mapa enquanto pausado. | M |
| RF-37 | Ver motivo de rejeição e reenviar após corrigir. | M |
| RF-38 | Co-líderes por PG. | F |
| RF-39 | Registro de presença / relatórios de PG. | F (fora do conceito "localizador") |

### 5.4 Painel do Admin de Igreja

| ID | Requisito | Prior. |
|---|---|:-:|
| RF-40 | Fila de **aprovação**: ver os PGs pendentes da sua igreja, incluindo endereço exato e ponto, e **aprovar** ou **rejeitar com motivo**. | M |
| RF-41 | Convidar, reenviar convite e desativar **líderes** da sua igreja. | M |
| RF-42 | Ver todos os PGs da igreja, pausar, arquivar e **transferir** para outro líder. | M |
| RF-43 | Tratar **reportes** dos PGs da igreja (marcar como procedente → pausa o PG; ou improcedente). | M |
| RF-44 | Indicadores **agregados**: PGs por status, solicitações por mês, % respondidas em até 72 h, PGs por bairro. **Sem dados nominais de visitantes.** | M |
| RF-45 | Alerta de solicitação sem resposta há mais de 7 dias (mostra **só a contagem**, para cobrar o líder). | D |
| RF-46 | Editar os dados públicos da própria igreja (horários de culto, endereço). | D |

### 5.5 Painel da Coordenação

| ID | Requisito | Prior. |
|---|---|:-:|
| RF-50 | CRUD de **igrejas** (nome, endereço, ponto, ativa/inativa). | M |
| RF-51 | Convidar e desativar **Admins de Igreja**. | M |
| RF-52 | Todas as funções do Admin de Igreja, em todas as igrejas. | M |
| RF-53 | Ver **log de auditoria** com filtros (usuário, ação, período). | M |
| RF-54 | Atender solicitações do titular (LGPD art. 18): localizar dados por e-mail/telefone, exportar (JSON) e excluir/anonimizar. | M |
| RF-55 | Configurações: prazo de revalidação, tamanho da célula de aproximação, textos legais (com versionamento). | D |
| RF-56 | Importar polígonos de bairros e da área urbana (GeoJSON). | M |
| RF-57 | Painel de indicadores consolidado (toda a cidade). | D |

### 5.6 Rotinas automáticas (diárias)

| ID | Requisito | Prior. |
|---|---|:-:|
| RF-60 | Expirar PGs sem revalidação há mais de 90 dias (sai do mapa; o líder é avisado). | M |
| RF-61 | Reativar PGs pausados cuja data de retorno chegou (pede revalidação). | D |
| RF-62 | **Apagar** solicitações de participação com mais de 30 dias (independentemente do status). | M |
| RF-63 | Apagar convites expirados há mais de 30 dias. | M |
| RF-64 | Apagar registros de auditoria com mais de 6 meses (os IPs já estão truncados). | M |
| RF-65 | Apagar reportes tratados há mais de 90 dias. | D |

---

## 6. Requisitos não funcionais

| ID | Categoria | Requisito |
|---|---|---|
| RNF-01 | Usabilidade | *Mobile-first*. O fluxo "abrir → achar PG → Quero participar" deve funcionar em até 3 toques/cliques depois do filtro. |
| RNF-02 | Acessibilidade | WCAG 2.2 nível AA: contraste, navegação por teclado, rótulos em formulários, lista como alternativa ao mapa. |
| RNF-03 | Desempenho | Página inicial com menos de 1,5 MB e interativa em menos de 3 s em 4G. O GeoJSON público é cacheado por 5 min. |
| RNF-04 | Disponibilidade | Meta de 99% mensal (adequado a um projeto voluntário). |
| RNF-05 | Idioma | Português do Brasil; datas em `dd/mm/aaaa`; fuso `America/Boa_Vista`. |
| RNF-06 | Manutenibilidade | Cobertura de testes ≥ 80% nos apps de domínio; lint (ruff) e checagem de segurança (bandit, pip-audit) no CI. |
| RNF-07 | Portabilidade | Tudo sobe com `docker compose up`; nenhum serviço proprietário obrigatório. |
| RNF-08 | Licenças | Apenas componentes de código aberto com licenças permissivas (MIT/BSD/Apache/PostgreSQL) ou copyleft compatível. |
| RNF-09 | Privacidade por padrão | Nenhum rastreador, Google Analytics, pixel ou fonte/CDN de terceiros. Bibliotecas JS servidas localmente. |
| RNF-10 | Atribuição | Exibir "© OpenStreetMap contributors" no mapa. |

---

## 7. LGPD — conformidade

> Não sou advogado; esta seção é uma base técnica para o MVP. Vale validar com quem responderá juridicamente pelo sistema (a igreja/associação ou você).

### 7.1 Por que este sistema é sensível
- A LGPD (art. 5º, II) classifica como **dado pessoal sensível** a convicção religiosa e a filiação a organização de caráter religioso.
- Saber que **"Fulano participa/quer participar de um PG adventista"** é, portanto, dado sensível — tanto do **líder** quanto do **visitante**.
- O endereço de um PG é, na prática, o **endereço residencial do anfitrião** associado à sua religião.
- O tratamento de dados sensíveis só pode ocorrer nas hipóteses do **art. 11**. Para este sistema, a hipótese adequada é o **consentimento específico e destacado** (art. 11, I).

### 7.2 Papéis
| Papel LGPD | Quem (definir antes de publicar) |
|---|---|
| **Controlador** | A instituição que mantém o sistema (igreja local, distrito ou associação). Se for você como pessoa física, registre isso. |
| **Operador** | Provedor de hospedagem / e-mail. |
| **Encarregado (DPO)** | Pessoa indicada, com e-mail de contato publicado na Política de Privacidade (art. 41). |

### 7.3 Inventário de dados (ROPA simplificado)

| Dado | Titular | Finalidade | Base legal | Quem vê | Retenção |
|---|---|---|---|---|---|
| Nome, e-mail, telefone (opcional) | Líder/Admin/Coordenação | Acesso ao sistema e contato administrativo | Art. 11, I (consentimento) — o vínculo com a igreja o torna sensível. **Todos os papéis** marcam, ao ativar a conta, uma caixa de consentimento separada dos Termos e não pré-marcada (`consentimento_versao`, `consentimento_em`). Revogação: desativar a conta | Próprio usuário, admin da igreja, coordenação | Enquanto ativo + 6 meses após desativação → anonimizar |
| Hash da senha (Argon2id), segredo TOTP (cifrado), códigos de recuperação (sha256) | Líder/Admin/Coordenação | Autenticação | Art. 11, II, "g" (prevenção à fraude e segurança do titular) | Ninguém (sistema) | Enquanto a conta existir |
| Tentativas de login malsucedidas (e-mail digitado, IP completo, data/hora) e histórico de bloqueios (só `sha256(e-mail\|ip)`) | Quem tenta entrar | Bloqueio por excesso de tentativas (django-axes) | Art. 11, II, "g" (prevenção à fraude e segurança) | Coordenação (Django Admin) | **30 dias** (rotina diária); sem histórico de logins bem-sucedidos do axes |
| **Endereço exato e ponto exato do PG** | Anfitrião/Líder | Verificação pelo admin e envio ao visitante (pelo líder) | Art. 11, I | Líder, admin da igreja, coordenação | Enquanto o PG existir; apagar ao arquivar + 30 dias |
| Ponto **aproximado** do PG | — (não identifica a casa) | Exibir no mapa | — | Público | Enquanto publicado |
| Nome, contato, mensagem do **visitante** | Visitante | Permitir que o líder o contate | Art. 11, I (consentimento na caixa do formulário) | **Só o líder do PG** | **30 dias** → exclusão automática |
| Registro do consentimento (versão do texto, data/hora) | Todos | Provar o consentimento (art. 8º, §2º) | Art. 7º, II / art. 11, II, "a" (cumprimento de obrigação legal) | Coordenação | Enquanto o dado vinculado existir + 6 meses |
| Log de auditoria (ação, usuário, data, IP truncado) | Usuários | Segurança e rastreabilidade | Art. 11, II, "g" (prevenção à fraude e segurança) | Coordenação / admin (escopo da igreja) | 6 meses |
| Localização do visitante ("Perto de mim") | Visitante | Ordenar por distância | **Não coletado** (processado só no navegador) | — | — |
| Reportes | Anônimo | Moderação | — (sem dados pessoais) | Admin / coordenação | 90 dias após tratado |

### 7.4 Requisitos LGPD

| ID | Requisito |
|---|---|
| LGPD-01 | **Minimização (art. 6º, III):** nenhum campo além dos listados no inventário. Proibido coletar CPF, data de nascimento, foto, endereço do visitante, gênero e estado civil. |
| LGPD-02 | **Consentimento específico e destacado (art. 11, I):** caixa **não pré-marcada**, com texto curto e claro, separada dos Termos, mencionando a finalidade ("permitir que o líder deste PG entre em contato com você") e o prazo de 30 dias. |
| LGPD-03 | Armazenar a **prova do consentimento**: versão do texto, data/hora e finalidade. |
| LGPD-04 | **Direitos do titular (art. 18):** página "Canal do Titular" com formulário para acesso, correção, exclusão, portabilidade e revogação do consentimento. Usuários logados fazem isso no próprio painel (exportar JSON, excluir conta). Prazo de resposta interno: 15 dias. |
| LGPD-05 | **Revogação** do consentimento tão fácil quanto concedê-lo: o e-mail de confirmação ao visitante traz um link "apagar minha solicitação". |
| LGPD-06 | **Política de Privacidade** em linguagem simples: controlador, encarregado, dados coletados, finalidades, bases legais, retenção, compartilhamento (nenhum), direitos e contato. |
| LGPD-07 | **Sem compartilhamento** com terceiros, sem publicidade, sem venda de dados, sem uso para outras finalidades (ex.: lista de marketing da igreja). |
| LGPD-08 | **Hospedagem preferencialmente no Brasil** (evita discussão sobre transferência internacional, art. 33). Na nuvem, usar região brasileira. |
| LGPD-09 | **Incidentes:** plano de resposta documentado; comunicar a ANPD e os titulares quando houver risco ou dano relevante, no prazo do regulamento da ANPD (Res. CD/ANPD nº 15/2024: 3 dias úteis). |
| LGPD-10 | **Crianças e adolescentes:** o sistema não coleta dados de menores. O formulário informa "para maiores de 18 anos; menores devem pedir a um responsável". |
| LGPD-11 | **Privacidade desde a concepção (art. 46, §2º):** aproximação de localização, criptografia de campos sensíveis, exclusão automática e logs sem dados pessoais. |
| LGPD-12 | E-mails de notificação ao líder **não contêm** os dados do visitante: só "Você tem uma nova solicitação no PG X — acesse o painel". |
| LGPD-13 | Logs de aplicação **nunca** registram e-mail, telefone, endereço ou mensagem. Usar máscara (`j***@g***.com`). |
| LGPD-14 | Manter um **RIPD** (Relatório de Impacto) simples, já que há dado sensível. Este documento serve de base. |

---

## 8. Segurança — NIST

Referências: **NIST CSF 2.0** (estrutura geral), **NIST SP 800-63B-4** (autenticação), **NIST SP 800-53 Rev. 5** (catálogo de controles, usado como referência) e **OWASP ASVS 5.0** nível 2 (verificação prática para web).

### 8.1 Mapeamento por função do CSF 2.0

| Função CSF 2.0 | O que o sistema faz |
|---|---|
| **GV — Governar** | Papéis definidos (seção 4), política de privacidade e segurança, responsável técnico e encarregado nomeados, revisão anual deste documento. |
| **ID — Identificar** | Inventário de dados (7.3), lista de dependências (SBOM via `pip-audit`/`pip freeze`), análise de riscos (seção 12). |
| **PR — Proteger** | Autenticação forte, RBAC, criptografia, cabeçalhos de segurança, validação de entrada, menor privilégio, backups cifrados (8.2–8.5). |
| **DE — Detectar** | Log de auditoria, alerta de muitas falhas de login, monitoramento de disponibilidade, verificação de dependências vulneráveis no CI. |
| **RS — Responder** | Plano de resposta a incidentes (`docs/INCIDENTES.md`): conter, avaliar, comunicar (ANPD/titulares), corrigir, registrar. |
| **RC — Recuperar** | Backup diário cifrado fora do servidor, teste de restauração mensal, procedimento de reconstrução por `docker compose`. |

### 8.2 Autenticação (SP 800-63B-4)

| ID | Requisito |
|---|---|
| SEC-01 | Senha com **mínimo de 15 caracteres** quando for o único fator (Líder sem MFA) e **mínimo de 8** quando combinada com MFA; aceitar **até 64+ caracteres** e qualquer caractere imprimível, incluindo espaços e Unicode. |
| SEC-02 | **Sem regras de composição** (não exigir maiúscula/símbolo) e **sem troca periódica obrigatória**. Troca obrigatória apenas se houver indício de comprometimento. |
| SEC-03 | Verificar a senha contra uma **lista de senhas vazadas/comuns** (lista local, ex.: `CommonPasswordValidator` ampliado) e contra o nome/e-mail do usuário. |
| SEC-04 | Hash **Argon2id** (`django.contrib.auth.hashers.Argon2PasswordHasher` como padrão). |
| SEC-05 | **MFA TOTP** obrigatório para Admin de Igreja e Coordenação; códigos de recuperação de uso único (armazenados com hash). |
| SEC-06 | **Limite de tentativas**: bloqueio progressivo após 5 falhas em 15 min por conta + IP (django-axes). |
| SEC-07 | Sessão: cookie `Secure`, `HttpOnly`, `SameSite=Lax`; expira após 30 min de inatividade para admins e 12 h para líderes; rotação do ID de sessão no login. |
| SEC-08 | Mensagens de erro de login e de recuperação de senha **não revelam** se o e-mail existe. |
| SEC-09 | Tokens (convite, recuperação, link de exclusão) gerados com `secrets` (≥ 128 bits), armazenados **somente como hash**, uso único e com expiração. |

### 8.3 Autorização e dados

| ID | Requisito |
|---|---|
| SEC-10 | **Toda** consulta de painel é filtrada por escopo (`igreja_id` / `lider_id`) no nível de *queryset*, nunca só no template. Testes automatizados de acesso indevido (IDOR) para cada view. |
| SEC-11 | IDs públicos não sequenciais (UUID/slug) em URLs e na API. |
| SEC-12 | Endereço exato **cifrado em repouso** (Fernet/AES via `cryptography`), chave em variável de ambiente, com suporte a rotação (MultiFernet). |
| SEC-13 | O ponto exato **nunca** sai em resposta pública (HTML, `data-*`, GeoJSON, meta tags, mensagens de erro). Teste automatizado verificando isso. |
| SEC-14 | O ponto público é derivado de forma **estável** (centro da célula da grade), nunca de um deslocamento aleatório recalculado a cada requisição (que permitiria descobrir o ponto real pela média). |
| SEC-15 | Banco acessível só pela rede interna do Docker; usuário do banco da aplicação **sem** permissão de superusuário. |
| SEC-16 | Upload de arquivos: **não existe** no MVP (reduz a superfície de ataque). |

### 8.4 Aplicação web

| ID | Requisito |
|---|---|
| SEC-20 | HTTPS obrigatório (TLS 1.2+), **HSTS** (1 ano, includeSubDomains). |
| SEC-21 | **CSP** restritiva: `default-src 'self'`; `img-src 'self' https://tile.openstreetmap.org data:`; sem `unsafe-inline`/`unsafe-eval`; JS e CSS sem *inline*. |
| SEC-22 | Cabeçalhos: `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin` (o servidor de tiles do OSM exige Referer), `Permissions-Policy: geolocation=(self), camera=(), microphone=()`, `X-Frame-Options: DENY`. |
| SEC-23 | Proteção CSRF do Django ativa em todos os formulários; ORM do Django sem SQL concatenado; templates com *autoescape*. |
| SEC-24 | *Rate limiting*: "Quero participar" com 5 envios/hora por IP e 20/dia por PG; "Reportar" com 10/hora por IP. |
| SEC-25 | `DEBUG=False` em produção, `ALLOWED_HOSTS` explícito, `SECRET_KEY` e demais segredos só em variáveis de ambiente (nunca no git). |
| SEC-26 | Django Admin em URL não padrão, restrito à Coordenação e com MFA. |

### 8.5 Operação

| ID | Requisito |
|---|---|
| SEC-30 | Backup diário do PostgreSQL (`pg_dump`) **cifrado** (age/restic) e enviado para fora do servidor; retenção de 30 dias; **teste de restauração mensal**. |
| SEC-31 | Atualizações: imagem base e dependências revisadas mensalmente; Dependabot/Renovate no repositório; `pip-audit` e `bandit` no CI bloqueiam o merge com vulnerabilidade alta. |
| SEC-32 | Log de auditoria **somente inserção** (sem edição/remoção pela aplicação, exceto pela rotina de retenção). |
| SEC-33 | IPs no log de auditoria **truncados** (IPv4 /24, IPv6 /48). |
| SEC-34 | Monitoramento simples de disponibilidade (ex.: Uptime Kuma, de código aberto) e alerta por e-mail. |
| SEC-35 | Princípio do menor privilégio no servidor: SSH só com chave, firewall liberando só 80/443/22, atualizações automáticas de segurança do SO. |

---

## 9. Regras de negócio

| ID | Regra |
|---|---|
| RN-01 | Todo PG pertence a **exatamente uma igreja** e tem **exatamente um líder responsável**. |
| RN-02 | Um líder só cria PGs vinculados à **sua** igreja. |
| RN-03 | O ponto do PG deve estar **dentro do polígono da área urbana de Boa Vista**. |
| RN-04 | O ponto público é o **centro da célula de 500 m × 500 m** (grade em SIRGAS 2000 / UTM 20N, EPSG:31980) que contém o ponto real. No mapa, é desenhado como círculo de 500 m de raio. |
| RN-05 | PG **Publicado** sem revalidação em 90 dias → **Expirado** automaticamente. |
| RN-06 | Alteração de endereço/ponto → volta a **Pendente**. As demais alterações mantêm o status. |
| RN-07 | Líder desativado → todos os seus PGs vão para **Pausado**, aguardando transferência. |
| RN-08 | Reporte marcado como procedente → PG vai para **Pausado** e o líder é notificado. |
| RN-09 | Solicitação de participação é apagada **30 dias** após a criação, sem exceção. |
| RN-10 | PG com "aceitando novos participantes = não" aparece no mapa, mas o botão "Quero participar" fica desabilitado. |
| RN-11 | Rejeição de PG exige **motivo** (texto obrigatório) visível ao líder. |
| RN-12 | Convite expira em 72 h; um e-mail só pode ter um convite pendente por vez. |
| RN-13 | Não é permitido apagar fisicamente um PG publicado: ele é **Arquivado** e os dados de localização são apagados após 30 dias. |

---

## 10. Escopo geográfico — Boa Vista (área urbana)

- **Centro inicial do mapa:** aprox. `2.8235, -60.6758`; zoom 13.
- **Limites (bbox provisório):** latitude `2.74` a `2.90`, longitude `-60.80` a `-60.62`. Use **apenas** enquanto o polígono oficial não estiver disponível; o mapa não deve permitir arrastar muito além disso (`maxBounds`).
- **Polígono da área urbana e bairros:** importar de GeoJSON (fontes possíveis: Prefeitura de Boa Vista, IBGE ou OpenStreetMap). Comando `importar_bairros` e `importar_area_urbana`.
- Se não houver polígonos de bairros no início do MVP, cadastrar só os **nomes** e o líder escolhe o bairro na lista; a validação de área urbana usa o bbox.
- Projeção métrica para cálculos: **EPSG:31980** (SIRGAS 2000 / UTM zona 20N). Armazenamento: **EPSG:4326**.

---

## 11. Stack recomendada (código aberto e estável)

| Camada | Tecnologia | Por quê |
|---|---|---|
| Linguagem | **Python 3.12** | Madura e estável |
| Framework web | **Django 5.2 LTS** | Suporte longo, segurança forte por padrão (CSRF, XSS, ORM), **Django Admin** e **GeoDjango** prontos |
| Banco | **PostgreSQL 16 + PostGIS 3.x** | Padrão de mercado para dados geográficos |
| Interatividade | **HTMX** + Django Templates | Sem build de SPA; menos dependências e menos superfície de ataque |
| Mapa | **Leaflet 1.9** (servido localmente) + **Leaflet.markercluster** | Leve, estável, BSD |
| Tiles | **OpenStreetMap** padrão no MVP (com atribuição e Referer). Futuro: **PMTiles autohospedado** (Protomaps) só de Boa Vista | Volume baixo cabe na política de uso do OSM; autohospedar elimina dependência e requisições a terceiros |
| CSS | **Pico.css** ou Tailwind (CLI *standalone*, sem Node em produção) | Simples, sem CDN |
| Autenticação | Django auth + **argon2-cffi** + **django-otp** (TOTP) + **django-axes** | Bibliotecas maduras |
| Segurança web | **django-csp**, **django-ratelimit**, `SecurityMiddleware` | Cabeçalhos e limites |
| Criptografia de campo | **cryptography** (Fernet/MultiFernet) | Padrão da comunidade Python |
| Rotinas | `manage.py tarefas_diarias` + **supercronic** em contêiner | Evita Celery/Redis no MVP |
| Servidor | **Gunicorn** + **Caddy** (HTTPS automático) | Simples e seguro |
| E-mail | SMTP de qualquer provedor | Sem dependência proprietária |
| Infra | **Docker Compose** em uma VPS (preferencialmente no Brasil) | Reprodutível |
| Qualidade | pytest-django, factory-boy, ruff, bandit, pip-audit, coverage | CI no GitHub Actions |
| Monitoramento | Uptime Kuma (opcional) | Código aberto |

**Por que não** Next.js/Firebase/Supabase: mais peças, dependência de serviços de terceiros e mais configuração de segurança manual. Django entrega admin, autenticação e GIS prontos, o que é ideal para um MVP feito por uma pessoa com ajuda do Claude Code.

---

## 12. Riscos

| Risco | Prob. | Impacto | Mitigação |
|---|:-:|:-:|---|
| Exposição do endereço residencial | Média | **Alto** | D4, SEC-12, SEC-13, SEC-14, testes automatizados |
| PG falso | Baixa | Médio | Convite + aprovação + reporte + revalidação |
| Pessoa mal-intencionada pede para participar | Média | Médio | O líder decide se e como passa o endereço; orientação no painel ("converse antes de passar o endereço") |
| Spam no "Quero participar" | Média | Baixo | Honeypot, rate limiting, tempo mínimo |
| Mapa desatualizado | Alta | Médio | Revalidação de 90 dias, lembretes |
| Bloqueio pelo servidor de tiles do OSM | Baixa | Médio | Cache do navegador, Referer correto, plano B com PMTiles |
| Falta de quem responda juridicamente pelos dados | Média | Alto | Definir controlador e encarregado **antes** de publicar |
| Conta de admin comprometida | Baixa | Alto | MFA obrigatório, bloqueio por tentativas, auditoria |

---

## 13. Fora do escopo do MVP

- App nativo (Android/iOS) — a versão web *mobile-first* atende.
- Chat entre visitante e líder.
- Presença, relatórios espirituais, estudos e materiais.
- Integração com sistemas oficiais da IASD (ACMS, SGC etc.).
- Cidades além de Boa Vista e área rural.
- Contas para visitantes, favoritos e notificações para visitantes.
- Pagamentos ou doações.

---

## 14. Critérios de aceite do MVP

1. Um visitante, no celular, abre o site, filtra por "quarta-feira, noite", usa "Perto de mim", abre um PG e envia "Quero participar" — **sem criar conta**.
2. Em nenhuma resposta pública (HTML, JSON, cabeçalhos) aparece o endereço exato, o ponto exato, o telefone ou o e-mail do líder (**teste automatizado**).
3. O líder recebe um e-mail **sem dados do visitante**, entra no painel, vê a solicitação e abre o WhatsApp com 1 clique.
4. É impossível criar conta sem convite válido (**teste automatizado**).
5. Um PG criado pelo líder só aparece no mapa depois da aprovação do Admin da Igreja.
6. Um líder da Igreja A não consegue ver nem editar nada da Igreja B, nem por URL direta (**teste de IDOR**).
7. A rotina diária expira PGs sem revalidação e apaga solicitações com mais de 30 dias (**teste automatizado**).
8. Admins só entram com MFA.
9. Política de Privacidade e Canal do Titular publicados; exportação e exclusão de dados funcionando.
10. `bandit`, `pip-audit` e `ruff` sem pendências altas; cobertura ≥ 80% nos apps de domínio.
11. Backup cifrado gerado e **restaurado com sucesso** em ambiente de teste.
12. Lighthouse: Acessibilidade ≥ 90 e Boas práticas ≥ 90 na página pública.

---

## 15. Pendências para o autor decidir

- [ ] Quem será o **controlador** dos dados (igreja, distrito, associação ou pessoa física)?
- [ ] Quem será o **encarregado** e qual o e-mail público?
- [ ] Domínio do site.
- [ ] Mostrar ou não o **primeiro nome do líder** na ficha pública (padrão: não mostrar).
- [ ] Lista oficial de **públicos-alvo** (sugestão: Geral, Jovens, Adolescentes, Casais, Famílias, Mulheres, Homens, Universitários, Terceira idade).
- [ ] Fonte dos **polígonos dos bairros** e da área urbana.
- [ ] Provedor de **e-mail SMTP** e de **hospedagem**.
