# Falhas

| data | o que quebrou | menor correção | tipo |
|---|---|---|---|
| 2026-12-26 | medir a busca com um processo por pasta (4.814 pastas) passou de 2 minutos | um processo só, lendo tudo: 0,5 s | infra |
| 2026-12-26 | títulos das tabelas cortados no celular | `white-space: normal` no título da linha empilhada | infra |
| 2026-12-26 | mensagens do programa saíram traduzidas em EN e ES, e ele responde em português | original dentro de `<code>` e tradução ao lado, por script | prompt |
