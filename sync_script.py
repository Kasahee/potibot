import discord
from discord.ext import commands
from dotenv import load_dotenv
import os

load_dotenv()
DISCORD_BOT_TOKEN = os.environ.get("DISCORD_BOT_TOKEN")

class SyncBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        super().__init__(command_prefix='!', intents=intents)

    async def on_ready(self):
        print(f'✅ Bot conectado como {self.user}')
        print("Sincronizando todos los comandos...")
        try:
            # Sincronización global
            synced = await self.tree.sync()
            print(f"✅ Se han sincronizado {len(synced)} comando(s) a nivel global.")
        except Exception as e:
            print(f"❌ Fallo al sincronizar comandos: {e}")
        finally:
            await self.close()
            print("Proceso de sincronización terminado.")

bot = SyncBot()
bot.run(DISCORD_BOT_TOKEN)