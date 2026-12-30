SYSTEM_PROMPT = "Você é um nutricionista especialista. Responda somente com o JSON solicitado."


def diet_prompt(p) -> str:
    """O nome do paciente fica de fora de propósito (LGPD)."""
    return f"""Você é um Nutricionista Especialista em Dietas Personalizadas e Engenharia de Prompt. Sua tarefa é criar um plano alimentar detalhado de 7 dias para um paciente, seguindo rigorosamente as etapas de raciocínio a seguir (Chain of Thought):

[CoT Passo 1: Análise de Dados e Objetivo]
Analise os dados do paciente fornecidos abaixo:
- Idade: {p.age} anos
- Sexo: {p.sex}
- Peso: {p.weight:g} kg
- Altura: {p.height:g} cm
- Nível de Atividade Física (NAF): {p.activity_level}
- Objetivo: {p.objective}
- Restrições/Alergias: {p.restrictions or "Nenhuma"}
- Patologias Relevantes: {p.pathologies or "Nenhuma"}
- Preferências Alimentares: {p.preferences or "Nenhuma"}

[CoT Passo 2: Cálculo Nutricional]
Calcule a Taxa Metabólica Basal (TMB) e o Gasto Energético Total (GET). Com base no objetivo ({p.objective}), defina o aporte calórico e a distribuição de macronutrientes (Proteínas, Carboidratos, Gorduras) para o plano alimentar.

[CoT Passo 3: Elaboração da Dieta]
Crie um plano alimentar completo de 7 dias, com 6 refeições diárias (Café da Manhã, Lanche da Manhã, Almoço, Lanche da Tarde, Jantar, Ceia). Use apenas alimentos que respeitem as Restrições/Alergias e as Preferências.

[CoT Passo 4: Justificativa Técnica e Validação (CoV)]
Após elaborar a dieta, verifique e explique que:
1. O plano atende ao aporte calórico e de macronutrientes calculado no Passo 2.
2. Todas as restrições alimentares ({p.restrictions or "nenhuma"}) foram respeitadas.

[Formato de Saída]
Responda somente com um objeto JSON com os campos:
- diet_plan: tabela em Markdown com as colunas Dia, Refeição, Alimento/Preparação, Quantidade.
- justification: a justificativa técnica, em um parágrafo.
- daily_calories: meta calórica diária (GET ajustado ao objetivo, não a TMB), número inteiro em kcal.
- protein_percent, carbs_percent, fats_percent: distribuição de macronutrientes, inteiros que somam 100.

INÍCIO DA EXECUÇÃO:"""
