import discord
from discord.ext import commands
from discord import app_commands
import asyncio
import random

class RaffleCommands(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="sorteo", description="Inicia un sorteo con un premio específico.")
    @app_commands.describe(premio="El premio a sortear.", duracion="Duración del sorteo en segundos (ej: 60, 3600).", canal="El canal donde se publicará el sorteo.")
    async def raffle(self, interaction: discord.Interaction, premio: str, duracion: int, canal: discord.TextChannel = None):
        if duracion <= 0:
            await interaction.response.send_message("❌ La duración del sorteo debe ser un número positivo de segundos.", ephemeral=True)
            return

        target_channel = canal if canal else interaction.channel
        
        giveaway_embed = discord.Embed(
            title="🎉 Sorteo en curso 🎉",
            description=f"**Premio:** {premio}\nReacciona con 🎉 para participar.",
            color=discord.Color.gold()
        )
        giveaway_embed.set_footer(text=f"Sorteo iniciado por {interaction.user.display_name}")
        
        giveaway_message = await target_channel.send(embed=giveaway_embed)
        await giveaway_message.add_reaction("🎉")

        await interaction.response.send_message(f"✅ Sorteo iniciado en {target_channel.mention} por {duracion} segundos.", ephemeral=True)

        await asyncio.sleep(duracion)

        updated_message = await target_channel.fetch_message(giveaway_message.id)
        
        users = []
        for reaction in updated_message.reactions:
            if str(reaction.emoji) == "🎉":
                users = [user async for user in reaction.users() if not user.bot]
                break
        
        winner = None
        if users:
            winner = random.choice(users)
        
        if winner:
            winner_embed = discord.Embed(
                title="🏆 ¡Sorteo Finalizado! 🏆",
                description=f"El ganador de **{premio}** es {winner.mention}!",
                color=discord.Color.green()
            )
            await updated_message.reply(embed=winner_embed)
        else:
            no_winner_embed = discord.Embed(
                title="❌ Sorteo Finalizado",
                description="Nadie participó en el sorteo.",
                color=discord.Color.red()
            )
            await updated_message.reply(embed=no_winner_embed)

async def setup(bot: commands.Bot):
    await bot.add_cog(RaffleCommands(bot))