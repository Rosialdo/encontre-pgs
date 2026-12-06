# Modelagem UML — Mapa de PGs BV

Todos os diagramas estão em **Mermaid**. O GitHub, o VS Code (extensão *Markdown Preview Mermaid Support*) e o Claude Code leem esse formato diretamente. Para gerar PNG: `npx -y @mermaid-js/mermaid-cli -i docs/UML.md -o docs/uml.png`.

Referências cruzadas: os códigos `RF-xx`, `RN-xx`, `SEC-xx` e `LGPD-xx` estão em `docs/REQUISITOS.md`.

---

## 1. Diagrama de casos de uso

```mermaid
flowchart LR
    V([👤 Visitante])
    L([👤 Líder de PG])
    A([👤 Admin de Igreja])
    C([👤 Coordenação])
    S([⏱ Rotina diária])

    subgraph Publico[Área pública]
        UC1(Ver mapa e lista de PGs)
        UC2(Filtrar / Perto de mim)
        UC3(Ver ficha do PG)
        UC4(Enviar Quero participar)
        UC5(Reportar problema)
        UC6(Exercer direitos LGPD)
    end

    subgraph PainelLider[Painel do Líder]
        UC10(Aceitar convite e criar senha)
        UC11(Criar / editar PG)
        UC12(Enviar PG para aprovação)
        UC13(Gerenciar solicitações)
        UC14(Revalidar PG)
        UC15(Pausar PG)
    end

    subgraph PainelAdmin[Painel do Admin de Igreja]
        UC20(Aprovar / rejeitar PG)
        UC21(Convidar / desativar líder)
        UC22(Transferir PG)
        UC23(Tratar reportes)
        UC24(Ver indicadores agregados)
    end

    subgraph PainelCoord[Painel da Coordenação]
        UC30(CRUD de igrejas)
        UC31(Convidar Admin de Igreja)
        UC32(Ver auditoria)
        UC33(Atender titular: exportar/excluir)
        UC34(Importar bairros e área urbana)
    end

    subgraph Rotinas[Rotinas automáticas]
        UC40(Expirar PGs sem revalidação)
        UC41(Apagar solicitações > 30 dias)
        UC42(Apagar logs > 6 meses)
    end

    V --> UC1 & UC2 & UC3 & UC4 & UC5 & UC6
    L --> UC10 & UC11 & UC12 & UC13 & UC14 & UC15
    A --> UC20 & UC21 & UC22 & UC23 & UC24
    C --> UC30 & UC31 & UC32 & UC33 & UC34
    C -. herda .-> A
    S --> UC40 & UC41 & UC42
    UC3 -. include .-> UC4
    UC11 -. include .-> UC12
```

---

## 2. Diagrama de classes (domínio)

```mermaid
classDiagram
    direction LR

    class Usuario {
        +UUID id
        +str nome
        +str email «único, login»
        +str telefone «opcional»
        +Papel papel
        +Igreja igreja «null p/ Coordenação»
        +bool is_active
        +bool mfa_ativo «propriedade: TOTP confirmado»
        +datetime termos_aceitos_em
        +str termos_versao
        +datetime consentimento_em
        +str consentimento_versao
        +int versao_sessao «incrementar derruba as sessões»
        +datetime criado_em
        +datetime desativado_em
        +pode_ver_pg(pg) bool
        +pode_aprovar(pg) bool
    }

    class Papel {
        <<enumeration>>
        COORDENACAO
        ADMIN_IGREJA
        LIDER
    }

    class Igreja {
        +UUID id
        +str nome
        +str slug
        +str endereco «público»
        +Point ponto «público, exato»
        +str horarios_culto
        +bool ativa
    }

    class Bairro {
        +int id
        +str nome
        +MultiPolygon geom «opcional»
        +Point centroide
    }

    class AreaUrbana {
        +int id
        +str nome
        +MultiPolygon geom
        +contem(ponto) bool
    }

    class PequenoGrupo {
        +UUID id
        +str slug
        +str nome
        +str descricao «≤500»
        +PublicoAlvo publico_alvo
        +DiaSemana dia_semana
        +time horario_inicio
        +int duracao_min
        +Frequencia frequencia
        +bool aceita_criancas
        +bool acessivel
        +bool aceitando_novos
        +EncryptedText endereco_exato «cifrado»
        +Point ponto_exato «privado»
        +Point ponto_publico «grade 500 m»
        +StatusPG status
        +str motivo_rejeicao
        +date pausado_ate
        +datetime validado_em
        +datetime publicado_em
        +Usuario aprovado_por
        +calcular_ponto_publico()
        +enviar_para_aprovacao()
        +aprovar(admin)
        +rejeitar(admin, motivo)
        +revalidar()
        +pausar(ate)
        +expirar()
        +arquivar()
    }

    class StatusPG {
        <<enumeration>>
        RASCUNHO
        PENDENTE
        PUBLICADO
        PAUSADO
        EXPIRADO
        REJEITADO
        ARQUIVADO
    }

    class SolicitacaoParticipacao {
        +UUID id
        +str nome
        +str contato
        +TipoContato tipo_contato
        +str mensagem «≤300»
        +StatusSolicitacao status
        +str consentimento_versao
        +datetime consentimento_em
        +str token_exclusao_hash
        +datetime criada_em
        +datetime expira_em «criada_em + 30d»
    }

    class Convite {
        +UUID id
        +str email
        +Papel papel
        +Igreja igreja
        +str token_hash «sha256»
        +datetime criado_em
        +datetime expira_em «+72h»
        +datetime usado_em
        +datetime revogado_em
        +Usuario criado_por «null = comando»
        +valido() bool
    }

    class TokenRecuperacaoSenha {
        +UUID id
        +Usuario usuario
        +str token_hash «sha256»
        +datetime criado_em
        +datetime expira_em «+1h»
        +datetime usado_em
    }

    class DispositivoTOTP {
        +Usuario user
        +bytes segredo «cifrado (MultiFernet)»
        +bigint last_t «impede reuso»
        +bool confirmed
        +verify_token(codigo) bool
    }

    class DispositivoRecuperacao {
        +Usuario user
        +gerar_codigos() list «10, mostrados uma vez»
        +verify_token(codigo) bool
    }

    class CodigoRecuperacao {
        +str codigo_hash «sha256»
        +datetime usado_em
    }

    class HistoricoBloqueio {
        +str chave «sha256(email|ip)»
        +int bloqueios
        +datetime ultimo_bloqueio_em
    }

    class Reporte {
        +UUID id
        +MotivoReporte motivo
        +str descricao «≤500»
        +StatusReporte status
        +Usuario tratado_por
        +datetime criado_em
        +datetime tratado_em
    }

    class RegistroAuditoria {
        +bigint id
        +Usuario ator «null = sistema»
        +str acao
        +str objeto_tipo
        +str objeto_id
        +json detalhes «sem PII»
        +str ip_truncado
        +datetime criado_em
    }

    class SolicitacaoTitular {
        +UUID id
        +TipoDireito tipo
        +str contato
        +str descricao
        +StatusSolicitacao status
        +datetime criada_em
        +datetime respondida_em
    }

    Usuario "1" --> "1" Papel
    Usuario "*" --> "0..1" Igreja : pertence
    Igreja "1" --> "*" PequenoGrupo : possui
    Usuario "1" --> "*" PequenoGrupo : lidera
    PequenoGrupo "*" --> "1" Bairro : localizado em
    PequenoGrupo "1" --> "1" StatusPG
    PequenoGrupo "1" --> "*" SolicitacaoParticipacao : recebe
    PequenoGrupo "1" --> "*" Reporte : recebe
    Convite "*" --> "0..1" Igreja
    Usuario "1" --> "*" Convite : cria
    Usuario "0..1" --> "*" RegistroAuditoria : gera
    Usuario "1" --> "*" TokenRecuperacaoSenha : recupera
    Usuario "1" --> "0..1" DispositivoTOTP : MFA
    Usuario "1" --> "0..1" DispositivoRecuperacao : MFA
    DispositivoRecuperacao "1" --> "*" CodigoRecuperacao : contém
    AreaUrbana ..> PequenoGrupo : valida ponto
```

**Enumerações auxiliares**

| Enum | Valores |
|---|---|
| `PublicoAlvo` | GERAL, JOVENS, ADOLESCENTES, CASAIS, FAMILIAS, MULHERES, HOMENS, UNIVERSITARIOS, TERCEIRA_IDADE |
| `DiaSemana` | DOM, SEG, TER, QUA, QUI, SEX, SAB |
| `Frequencia` | SEMANAL, QUINZENAL |
| `TipoContato` | WHATSAPP, EMAIL |
| `StatusSolicitacao` | NOVA, CONTATADA, ENCERRADA |
| `MotivoReporte` | NAO_EXISTE, INFO_ERRADA, CONTEUDO_INADEQUADO, OUTRO |
| `StatusReporte` | ABERTO, PROCEDENTE, IMPROCEDENTE |
| `TipoDireito` | ACESSO, CORRECAO, EXCLUSAO, PORTABILIDADE, REVOGACAO |

---

## 3. Modelo entidade-relacionamento (banco)

```mermaid
erDiagram
    IGREJA ||--o{ USUARIO : "tem"
    IGREJA ||--o{ PEQUENO_GRUPO : "possui"
    USUARIO ||--o{ PEQUENO_GRUPO : "lidera"
    BAIRRO ||--o{ PEQUENO_GRUPO : "contém"
    PEQUENO_GRUPO ||--o{ SOLICITACAO_PARTICIPACAO : "recebe"
    PEQUENO_GRUPO ||--o{ REPORTE : "recebe"
    USUARIO ||--o{ CONVITE : "cria"
    IGREJA ||--o{ CONVITE : "destino"
    USUARIO ||--o{ REGISTRO_AUDITORIA : "gera"
    USUARIO ||--o{ TOKEN_RECUPERACAO_SENHA : "recupera"
    USUARIO ||--o| DISPOSITIVO_TOTP : "MFA"
    USUARIO ||--o| DISPOSITIVO_RECUPERACAO : "MFA"
    DISPOSITIVO_RECUPERACAO ||--o{ CODIGO_RECUPERACAO : "contém"

    IGREJA {
        uuid id PK
        varchar nome
        varchar slug UK
        varchar endereco
        geometry ponto "Point 4326"
        text horarios_culto
        bool ativa
    }
    USUARIO {
        uuid id PK
        varchar nome
        varchar email UK
        varchar telefone "nullable"
        varchar papel
        uuid igreja_id FK "nullable"
        varchar password "argon2id"
        bool is_active
        timestamptz termos_aceitos_em
        varchar termos_versao
        timestamptz consentimento_em
        varchar consentimento_versao
        int versao_sessao
        timestamptz criado_em
        timestamptz desativado_em "nullable"
    }
    BAIRRO {
        int id PK
        varchar nome UK
        geometry geom "MultiPolygon 4326 nullable"
        geometry centroide "Point 4326"
    }
    PEQUENO_GRUPO {
        uuid id PK
        varchar slug UK
        uuid igreja_id FK
        uuid lider_id FK
        int bairro_id FK
        varchar nome
        varchar descricao
        varchar publico_alvo
        smallint dia_semana
        time horario_inicio
        smallint duracao_min
        varchar frequencia
        bool aceita_criancas
        bool acessivel
        bool aceitando_novos
        bytea endereco_exato_cifrado
        geometry ponto_exato "Point 4326 PRIVADO"
        geometry ponto_publico "Point 4326"
        varchar status
        text motivo_rejeicao
        date pausado_ate
        timestamptz validado_em
        timestamptz publicado_em
        uuid aprovado_por_id FK
    }
    SOLICITACAO_PARTICIPACAO {
        uuid id PK
        uuid pg_id FK
        varchar nome
        varchar contato
        varchar tipo_contato
        varchar mensagem
        varchar status
        varchar consentimento_versao
        timestamptz consentimento_em
        varchar token_exclusao_hash
        timestamptz criada_em
        timestamptz expira_em
    }
    CONVITE {
        uuid id PK
        varchar email
        varchar papel
        uuid igreja_id FK
        varchar token_hash UK
        timestamptz criado_em
        timestamptz expira_em
        timestamptz usado_em
        timestamptz revogado_em
        uuid criado_por_id FK "nullable"
    }
    TOKEN_RECUPERACAO_SENHA {
        uuid id PK
        uuid usuario_id FK
        varchar token_hash UK
        timestamptz criado_em
        timestamptz expira_em
        timestamptz usado_em
    }
    DISPOSITIVO_TOTP {
        int id PK
        uuid user_id FK "UK"
        bytea segredo "cifrado"
        bigint last_t
        bool confirmed
        int throttling_failure_count
    }
    DISPOSITIVO_RECUPERACAO {
        int id PK
        uuid user_id FK "UK"
        bool confirmed
        int throttling_failure_count
    }
    CODIGO_RECUPERACAO {
        bigint id PK
        int dispositivo_id FK
        varchar codigo_hash "sha256"
        timestamptz usado_em
    }
    HISTORICO_BLOQUEIO {
        bigint id PK
        varchar chave UK "sha256(email|ip)"
        int bloqueios
        timestamptz ultimo_bloqueio_em
    }
    REPORTE {
        uuid id PK
        uuid pg_id FK
        varchar motivo
        varchar descricao
        varchar status
        uuid tratado_por_id FK
        timestamptz criado_em
        timestamptz tratado_em
    }
    REGISTRO_AUDITORIA {
        bigint id PK
        uuid ator_id FK "nullable"
        varchar acao
        varchar objeto_tipo
        varchar objeto_id
        jsonb detalhes
        varchar ip_truncado
        timestamptz criado_em
    }
```

Índices recomendados: `GIST(ponto_publico)`, `GIST(bairro.geom)`, `(status, igreja_id)`, `(lider_id, status)`, `solicitacao(expira_em)`, `registro_auditoria(criado_em)`.

---

## 4. Máquina de estados do Pequeno Grupo

```mermaid
stateDiagram-v2
    [*] --> RASCUNHO : líder cria
    RASCUNHO --> PENDENTE : enviar para aprovação
    PENDENTE --> PUBLICADO : admin aprova
    PENDENTE --> REJEITADO : admin rejeita (motivo obrigatório)
    REJEITADO --> PENDENTE : líder corrige e reenvia
    PUBLICADO --> PENDENTE : líder altera endereço/ponto (RN-06)
    PUBLICADO --> PAUSADO : líder/admin pausa · reporte procedente · líder desativado
    PAUSADO --> PUBLICADO : retomar (com revalidação)
    PUBLICADO --> EXPIRADO : 90 dias sem revalidar (rotina)
    EXPIRADO --> PUBLICADO : líder revalida
    PUBLICADO --> ARQUIVADO : líder/admin arquiva
    PAUSADO --> ARQUIVADO
    EXPIRADO --> ARQUIVADO
    REJEITADO --> ARQUIVADO
    RASCUNHO --> [*] : líder exclui rascunho
    ARQUIVADO --> [*] : localização apagada após 30 dias

    note right of PUBLICADO
        Único estado visível
        no mapa público
    end note
```

---

## 5. Sequência — convite e ativação de líder

```mermaid
sequenceDiagram
    autonumber
    actor A as Admin de Igreja
    participant P as Painel (Django)
    participant DB as PostgreSQL
    participant M as SMTP
    actor L as Novo líder

    A->>P: Convidar líder (e-mail)
    P->>P: checa permissão (igreja do admin)
    P->>P: token = secrets.token_urlsafe(32)
    P->>DB: INSERT Convite(email, papel=LIDER, igreja, sha256(token), expira=+72h)
    P->>DB: INSERT RegistroAuditoria(convite_criado)
    P->>M: e-mail com link /convite/{token}
    M-->>L: e-mail
    L->>P: GET /convite/{token}
    P->>DB: busca por sha256(token), válido e não usado?
    alt inválido ou expirado
        P-->>L: "Convite inválido ou expirado" (mensagem genérica)
    else válido
        P-->>L: formulário: nome, senha, aceite de termos e consentimento
        L->>P: POST dados
        P->>P: valida senha (≥15 sem MFA / ≥8 com MFA, lista de vazadas)
        P->>DB: INSERT Usuario (argon2id) + UPDATE Convite.usado_em
        P->>DB: INSERT RegistroAuditoria(conta_criada)
        P-->>L: redireciona ao painel (oferece ativar MFA)
    end
```

---

## 6. Sequência — cadastro e aprovação de PG

```mermaid
sequenceDiagram
    autonumber
    actor L as Líder
    participant P as Painel
    participant G as geoprivacidade.py
    participant DB as PostgreSQL + PostGIS
    participant M as SMTP
    actor A as Admin de Igreja

    L->>P: Novo PG (dados + clique no mapa + endereço)
    P->>DB: AreaUrbana.contem(ponto)?
    alt fora da área urbana
        P-->>L: erro "O ponto precisa estar na área urbana de Boa Vista"
    else dentro
        P->>DB: Bairro que contém o ponto
        P->>G: calcular_ponto_publico(ponto_exato)
        G->>G: transforma p/ EPSG:31980 → célula de 500 m → centro → volta p/ 4326
        G-->>P: ponto_publico
        P->>P: cifra endereco_exato (Fernet)
        P->>DB: INSERT PG(status=PENDENTE)
        P->>DB: Auditoria(pg_enviado)
        P->>M: avisa admins da igreja (sem endereço no e-mail)
        A->>P: Fila de aprovação
        P->>DB: PGs PENDENTE da igreja do admin
        P-->>A: dados + mapa com ponto exato
        alt aprova
            A->>P: Aprovar
            P->>DB: status=PUBLICADO, validado_em=agora, aprovado_por
            P->>M: avisa líder "PG publicado"
        else rejeita
            A->>P: Rejeitar + motivo
            P->>DB: status=REJEITADO, motivo
            P->>M: avisa líder com o motivo
        end
        P->>DB: Auditoria(pg_aprovado | pg_rejeitado)
    end
```

---

## 7. Sequência — visitante pede para participar

```mermaid
sequenceDiagram
    autonumber
    actor V as Visitante
    participant B as Navegador (Leaflet)
    participant P as Django (público)
    participant DB as PostgreSQL
    participant M as SMTP
    actor L as Líder

    V->>B: abre o site
    B->>P: GET /api/pgs.geojson
    P->>DB: SELECT campos públicos WHERE status=PUBLICADO
    P-->>B: GeoJSON (ponto_publico, sem endereço/contato)
    opt Perto de mim
        B->>B: navigator.geolocation (fica no navegador)
        B->>B: ordena por distância localmente
    end
    V->>B: abre PG e clica "Quero participar"
    B->>P: POST /pg/{slug}/participar (nome, contato, msg, consentimento, honeypot)
    P->>P: rate limit · honeypot · tempo mínimo · consentimento marcado?
    alt rejeitado
        P-->>B: erro amigável
    else aceito
        P->>DB: INSERT Solicitacao(expira_em = +30 dias, token_exclusao_hash)
        P->>M: e-mail ao líder: "Nova solicitação no PG X" (sem dados do visitante)
        opt contato é e-mail
            P->>M: confirmação ao visitante com link "apagar minha solicitação"
        end
        P-->>B: "Pronto! O líder vai entrar em contato."
        L->>P: abre o painel → Solicitações
        P-->>L: nome, contato, mensagem + botão wa.me
        L->>P: marca CONTATADA
    end
```

---

## 8. Sequência — rotina diária

```mermaid
sequenceDiagram
    autonumber
    participant C as supercronic (03:00)
    participant T as manage.py tarefas_diarias
    participant DB as PostgreSQL
    participant M as SMTP

    C->>T: executa
    T->>DB: PGs PUBLICADO com validado_em < hoje-75/85 dias
    T->>M: lembretes de revalidação
    T->>DB: UPDATE status=EXPIRADO WHERE validado_em < hoje-90d
    T->>M: avisa líderes de PGs expirados
    T->>DB: PAUSADO com pausado_ate <= hoje → lembrete de retomada
    T->>DB: DELETE Solicitacao WHERE expira_em < agora
    T->>DB: DELETE Convite WHERE expira_em < agora-30d
    T->>DB: apaga localização de ARQUIVADO há > 30d
    T->>DB: DELETE RegistroAuditoria WHERE criado_em < agora-6 meses
    T->>DB: INSERT Auditoria(rotina_executada, contagens)
```

---

## 9. Atividade — cálculo do ponto público (RN-04)

```mermaid
flowchart TD
    A[ponto_exato em EPSG:4326] --> B[transformar para EPSG:31980<br/>SIRGAS 2000 / UTM 20N]
    B --> C["x_cel = floor(x / 500) * 500 + 250<br/>y_cel = floor(y / 500) * 500 + 250"]
    C --> D[transformar de volta para EPSG:4326]
    D --> E[salvar em ponto_publico]
    E --> F{ponto_exato mudou?}
    F -- sim --> B
    F -- não --> G[fim · valor estável, sem aleatoriedade]
```

> Determinístico de propósito: um deslocamento aleatório recalculado permitiria estimar a casa pela média de várias consultas (SEC-14).

---

## 10. Componentes e implantação

```mermaid
flowchart LR
    subgraph Internet
        U[Navegador<br/>Leaflet + HTMX]
        OSM[(tile.openstreetmap.org)]
    end

    subgraph VPS[VPS · Docker Compose]
        CADDY[Caddy<br/>HTTPS + HSTS]
        subgraph APP[web: Django 5.2 + Gunicorn]
            PUB[app publico<br/>mapa, lista, GeoJSON]
            PAI[app painel<br/>líder / admin]
            CON[app contas<br/>convite, MFA, axes]
            GRP[app grupos<br/>PG, bairro, geoprivacidade]
            SOL[app solicitacoes]
            MOD[app moderacao]
            AUD[app auditoria]
            PRI[app privacidade<br/>direitos do titular]
            ADM[Django Admin<br/>só Coordenação]
        end
        CRON[cron: supercronic<br/>tarefas_diarias]
        DB[(PostgreSQL 16<br/>+ PostGIS)]
        BK[backup: pg_dump + age]
    end

    SMTP[(Servidor SMTP)]
    OFF[(Armazenamento externo<br/>de backups)]

    U -- HTTPS --> CADDY --> APP
    U -- tiles --> OSM
    APP --> DB
    CRON --> DB
    CRON --> SMTP
    APP --> SMTP
    BK --> DB
    BK --> OFF
```

---

## 11. Mapa de rotas (URLs)

| Rota | Método | Acesso | Descrição |
|---|---|---|---|
| `/` | GET | Público | Mapa + lista + filtros |
| `/pg/<slug>/` | GET | Público | Ficha do PG |
| `/pg/<slug>/participar/` | POST | Público | Quero participar (HTMX) |
| `/pg/<slug>/reportar/` | POST | Público | Reportar problema |
| `/api/pgs.geojson` | GET | Público | Somente campos públicos; cache de 5 min |
| `/api/igrejas.geojson` | GET | Público | Igrejas ativas |
| `/privacidade/`, `/termos/`, `/consentimento/`, `/titular/` | GET/POST | Público | LGPD (textos versionados) |
| `/solicitacao/apagar/<token>/` | GET/POST | Público | Revogar e apagar a solicitação |
| `/convite/<token>/` → `/convite/aceitar/` | GET/POST | Público (token) | Ativar conta (o token sai da URL) |
| `/entrar/`, `/entrar/verificacao/`, `/sair/` (POST) | — | — | Login, 2º fator (TOTP ou código de recuperação), logout |
| `/senha/recuperar/`, `/senha/redefinir/<token>/` → `/senha/redefinir/` | GET/POST | Público (token) | Recuperação de senha |
| `/painel/` | GET | Logado | Painel conforme o papel |
| `/painel/seguranca/…` | GET/POST | Logado | MFA, códigos de recuperação, troca de senha, encerrar sessões, últimos acessos |
| `/painel/convites/…` | GET/POST | Admin/Coord. | Convites: criar, reenviar, revogar (escopo) |
| `/painel/usuarios/…` | GET/POST | Admin/Coord. | Lista e desativação (escopo) |
| `/painel/pgs/…` | CRUD | Líder (os seus) | Gestão de PGs |
| `/painel/solicitacoes/…` | GET/POST | Líder | Caixa de solicitações |
| `/painel/aprovacoes/…` | GET/POST | Admin/Coord. | Fila de aprovação |
| `/painel/reportes/…` | GET/POST | Admin/Coord. | Moderação |
| `/painel/indicadores/` | GET | Admin/Coord. | Só agregados |
| `/painel/auditoria/` | GET | Admin/Coord. | Logs (escopo) |
| `/gestao-<aleatorio>/` | — | Coordenação + MFA | Django Admin |

### Contrato do GeoJSON público (`/api/pgs.geojson`)

```json
{
  "type": "FeatureCollection",
  "features": [{
    "type": "Feature",
    "geometry": { "type": "Point", "coordinates": [-60.6725, 2.8225] },
    "properties": {
      "slug": "pg-esperanca-a1b2",
      "nome": "PG Esperança",
      "publico_alvo": "FAMILIAS",
      "dia_semana": "QUA",
      "horario_inicio": "19:30",
      "frequencia": "SEMANAL",
      "igreja": "IASD Central",
      "bairro": "Centro",
      "aceita_criancas": true,
      "acessivel": false,
      "aceitando_novos": true,
      "raio_aprox_m": 500
    }
  }]
}
```

**Proibido** neste payload: `ponto_exato`, `endereco_exato`, qualquer dado do líder (exceto o primeiro nome, se essa opção for aprovada), `id` interno, `status`.
