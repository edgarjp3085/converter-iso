# Converter ISO (bin2iso)

Converte imagens de disco **.bin/.cue para .iso**, extraindo os 2048 bytes de dados de cada setor da primeira faixa de dados. Faixas de áudio não existem em ISO e são ignoradas.

Útil para rodar imagens antigas de CD em emuladores e ferramentas que só aceitam `.iso`.

## Requisitos

- Python 3.8+ (só biblioteca padrão; a interface gráfica usa Tkinter, que já vem com o Python no Windows)

## Como usar

**Interface gráfica** — abre uma janela para escolher o arquivo `.cue`:

```bash
python bin2iso.py
```

No Windows, também dá para dar dois cliques em `convert.bat`.

**Linha de comando:**

```bash
python bin2iso.py jogo.cue            # gera jogo.iso ao lado
python bin2iso.py jogo.cue saida.iso  # nome de saída personalizado
```

## Modos suportados

| Modo do .cue | Tamanho do setor | Offset dos dados |
|---|---|---|
| MODE1/2048 | 2048 | 0 |
| MODE1/2352 | 2352 | 16 |
| MODE2/2336 | 2336 | 8 |
| MODE2/2352 | 2352 | 24 |
