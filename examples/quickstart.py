from call402_tools import Call402Client
from call402_tools.langchain_tools import get_langchain_tools

client = Call402Client()
tools = {t.name: t for t in get_langchain_tools(client)}
print(tools["call402_domain_expiry"].invoke({"domain": "stripe.com"})[:400])
print("starter claimed:", client.starter_claimed, "balance:", client.balance_usd())
