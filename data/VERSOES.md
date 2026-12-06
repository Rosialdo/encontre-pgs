# Dados de terceiros versionados

Arquivos de dados públicos usados pela aplicação. Nenhum contém dados pessoais.

## Lista de senhas vazadas/comuns [SEC-03]

| Campo | Valor |
|---|---|
| Arquivo | `senhas/senhas-comuns-ncsc-100k.txt.gz` |
| Origem | [SecLists](https://github.com/danielmiessler/SecLists), `Passwords/Common-Credentials/100k-most-used-passwords-NCSC.txt` (lista do NCSC britânico com as 100 mil senhas mais frequentes no Have I Been Pwned) |
| Versão | commit `c2920da8a685ea1a0c88ddbe0898a650b006ba5d` |
| Licença | MIT (SecLists) |
| SHA-256 do original | `c2e5696882c603b76bb67a47ee970897e5a76fc4c3f5547abe3d0ca340c576e0` (99 840 linhas) |
| SHA-256 do `.gz` | `2b132ba917e2ceb50624605627401b091c68d4c16c2c78811247f80ba9467fb2` (97 746 senhas) |

**Transformação:** cada linha foi aparada e convertida para minúsculas (o
`CommonPasswordValidator` do Django compara em minúsculas); linhas vazias e
repetidas foram removidas; o resultado foi ordenado e comprimido com gzip nível 9
e `mtime=0`, para que o arquivo seja reprodutível.

Para atualizar: baixe o arquivo no novo commit, repita a transformação, atualize
esta tabela e rode `make test` (o teste confere o SHA-256 do `.gz`).
