# HW1 – LLM Tool Use: Personal Finance Calculator

Domácí úkol 1 — ukázka volání LLM API s vlastními nástroji (tools).

## Co skript dělá

1. Pošle uživatelský dotaz do OpenAI API (GPT-4o).
2. LLM rozhodne, který nástroj (výpočetní funkci) zavolat a s jakými parametry.
3. Skript funkci zavolá a výsledek vrátí zpět LLM.
4. LLM odpověď přeloží do lidsky čitelné formy.

Smyčka se opakuje, dokud LLM neskončí se všemi potřebnými výpočty.

## Nástroje (tools)

| Funkce | Popis |
|---|---|
| `calculate_compound_interest` | Budoucí hodnota investice (složený úrok) |
| `calculate_mortgage_payment` | Měsíční splátka hypotéky |
| `calculate_savings_goal` | Za kolik měsíců dosáhnu cílové úspory |

## Spuštění

```bash
# Nainstaluj závislosti
uv sync

# Vlož API klíč
echo "OPENAI_API_KEY=sk-..." > .env

# Spusť
uv run main.py
```
