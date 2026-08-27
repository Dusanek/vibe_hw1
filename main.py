import os
import json
import math
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))


# --- Implementace nástrojů (výpočetní funkce) ---

def calculate_compound_interest(principal: float, annual_rate_pct: float, years: int) -> dict:
    """Budoucí hodnota investice se složeným úrokem: FV = P * (1 + r)^n"""
    rate = annual_rate_pct / 100
    future_value = principal * (1 + rate) ** years
    earned = future_value - principal
    return {
        "principal": principal,
        "annual_rate_pct": annual_rate_pct,
        "years": years,
        "future_value": round(future_value, 2),
        "interest_earned": round(earned, 2),
    }


def calculate_mortgage_payment(principal: float, annual_rate_pct: float, years: int) -> dict:
    """Měsíční splátka hypotéky (anuita): M = P * r*(1+r)^n / ((1+r)^n - 1)"""
    monthly_rate = annual_rate_pct / 100 / 12
    n = years * 12
    if monthly_rate == 0:
        monthly_payment = principal / n
    else:
        monthly_payment = principal * (monthly_rate * (1 + monthly_rate) ** n) / ((1 + monthly_rate) ** n - 1)
    total_paid = monthly_payment * n
    return {
        "principal": principal,
        "annual_rate_pct": annual_rate_pct,
        "years": years,
        "monthly_payment": round(monthly_payment, 2),
        "total_paid": round(total_paid, 2),
        "total_interest": round(total_paid - principal, 2),
    }


def calculate_savings_goal(target_amount: float, monthly_savings: float, annual_rate_pct: float) -> dict:
    """Počet měsíců potřebných k dosažení cílové částky při pravidelném spoření."""
    monthly_rate = annual_rate_pct / 100 / 12
    if monthly_rate == 0:
        months = math.ceil(target_amount / monthly_savings)
    else:
        # n = log(1 + FV*r/PMT) / log(1+r)
        months = math.ceil(
            math.log(1 + target_amount * monthly_rate / monthly_savings) / math.log(1 + monthly_rate)
        )
    years = months // 12
    remaining_months = months % 12
    return {
        "target_amount": target_amount,
        "monthly_savings": monthly_savings,
        "annual_rate_pct": annual_rate_pct,
        "months_needed": months,
        "years": years,
        "remaining_months": remaining_months,
    }


# --- Definice nástrojů pro LLM (JSON schéma) ---

tools = [
    {
        "type": "function",
        "function": {
            "name": "calculate_compound_interest",
            "description": (
                "Vypočítá budoucí hodnotu investice pomocí složeného úroku. "
                "Vrátí celkovou budoucí hodnotu a vydělané úroky."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "principal": {"type": "number", "description": "Počáteční investovaná částka v Kč"},
                    "annual_rate_pct": {"type": "number", "description": "Roční úroková sazba v procentech, např. 5 pro 5 %"},
                    "years": {"type": "integer", "description": "Počet let, po která je částka investována"},
                },
                "required": ["principal", "annual_rate_pct", "years"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_mortgage_payment",
            "description": (
                "Vypočítá měsíční splátku hypotéky. "
                "Vrátí výši splátky, celkově zaplacenou částku a celkové úroky."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "principal": {"type": "number", "description": "Výše úvěru v Kč"},
                    "annual_rate_pct": {"type": "number", "description": "Roční úroková sazba v procentech, např. 4.5 pro 4,5 %"},
                    "years": {"type": "integer", "description": "Doba splatnosti v letech"},
                },
                "required": ["principal", "annual_rate_pct", "years"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_savings_goal",
            "description": (
                "Vypočítá, za kolik měsíců dosáhnu cílové úspory "
                "při pravidelném měsíčním vkladu a složeném úroku."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "target_amount": {"type": "number", "description": "Cílová naspořená částka v Kč"},
                    "monthly_savings": {"type": "number", "description": "Pravidelný měsíční vklad v Kč"},
                    "annual_rate_pct": {"type": "number", "description": "Roční úroková sazba spořicího účtu v procentech"},
                },
                "required": ["target_amount", "monthly_savings", "annual_rate_pct"],
            },
        },
    },
]

# Mapování názvu nástroje na jeho Python funkci
available_functions = {
    "calculate_compound_interest": calculate_compound_interest,
    "calculate_mortgage_payment": calculate_mortgage_payment,
    "calculate_savings_goal": calculate_savings_goal,
}


# --- Hlavní smyčka: opakuje volání LLM, dokud nejsou vyřešeny všechny nástroje ---

def run_finance_assistant(user_question: str, model: str = "gpt-4o") -> str:
    messages = [
        {
            "role": "system",
            "content": (
                "Jsi přátelský osobní finanční asistent. "
                "Pro přesné výpočty používej dostupné nástroje "
                "a výsledky vysvětli uživateli srozumitelně česky."
            ),
        },
        {"role": "user", "content": user_question},
    ]

    print(f"\nDotaz: {user_question}\n")

    while True:
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=tools,
            tool_choice="auto",
        )

        message = response.choices[0].message

        # LLM už nechce volat žádný nástroj — máme finální odpověď
        if not message.tool_calls:
            return message.content

        # Zpracujeme všechna volání nástrojů, která LLM požaduje
        messages.append(message)

        for tool_call in message.tool_calls:
            fn_name = tool_call.function.name
            fn_args = json.loads(tool_call.function.arguments)

            print(f"  [volání nástroje] {fn_name}({fn_args})")

            fn_result = available_functions[fn_name](**fn_args)

            print(f"  [výsledek nástroje] {fn_result}\n")

            # Výsledek vrátíme zpět do konverzace jako zprávu role "tool"
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "name": fn_name,
                "content": json.dumps(fn_result),
            })


# --- Ukázkové dotazy ---

dotazy = [
    "Investuji 100 000 Kč při ročním úroku 6 % na 10 let. Kolik budu mít?",
    "Jaká bude měsíční splátka hypotéky 3 500 000 Kč při sazbě 4,5 % na 30 let?",
    "Chci naspořit 500 000 Kč. Odkládám 8 000 Kč měsíčně a spořicí účet nese 3,5 % ročně. Za jak dlouho toho dosáhnu?",
]

for dotaz in dotazy:
    odpoved = run_finance_assistant(dotaz)
    print(f"Asistent: {odpoved}\n")
    print("-" * 70)
