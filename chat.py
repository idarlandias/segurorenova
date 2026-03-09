from openai import OpenAI

client = OpenAI(
    api_key="sk_cd140fc94ae43985d5025361abbe45de",
    base_url="https://api.inceptionlabs.ai/v1",
)

historico = [
    {"role": "system", "content": "Você é um assistente útil em português brasileiro."}
]

print("Chat iniciado! Digite 'sair' para encerrar.\n")

while True:
    usuario = input("Você: ")
    if usuario.lower() == "sair":
        break

    historico.append({"role": "user", "content": usuario})

    response = client.chat.completions.create(
        model="mercury-2", messages=historico, max_tokens=1000
    )

    resposta = response.choices[0].message.content
    historico.append({"role": "assistant", "content": resposta})

    print(f"\nAssistente: {resposta}\n")
