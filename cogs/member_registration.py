import discord
from discord.ext import commands
from discord import app_commands
import aiohttp
import os
import asyncio

class MemberRegistration(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.albion_guild_id = self.bot.albion_guild_id
        self.member_role_id = int(self.bot.member_role_id)
        self.ally_id = self.bot.ally_id
        self.ally_role_id = int(self.bot.ally_role_id)

    @app_commands.command(name="register", description="Registra tu cuenta de Albion Online para obtener el rol de miembro.")
    async def register(self, interaction: discord.Interaction, player_name: str):
        await interaction.response.defer(thinking=True)
        player_name_lower = player_name.lower()

        if str(interaction.user.id) in [info.get("discord_id") for info in self.bot.registrations.values()]:
            await interaction.followup.send(f"⚠️ Ya estás registrado con un nombre de jugador.", ephemeral=True)
            return

        if player_name_lower in self.bot.registrations:
            await interaction.followup.send(f"❌ El nombre de jugador '{player_name}' ya ha sido registrado. Por favor, contacta a un administrador si crees que es un error.")
            return
        
        try:
            url_player = f"https://gameinfo.albiononline.com/api/gameinfo/search?q={player_name}"
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url_player) as response:
                    data = await response.json()
            
            if not data or not data.get("players"):
                await interaction.followup.send("❌ Jugador no encontrado. Revisa que el nombre esté escrito correctamente.")
                return

            found_player = data["players"][0]
            albion_id_jugador = found_player["Id"]
            
            guild_id_jugador = found_player.get("GuildId")
            ally_id_jugador = found_player.get("AllianceId")

            if guild_id_jugador == self.albion_guild_id:
                guild_miembro = interaction.guild.get_role(self.member_role_id)
                if guild_miembro:
                    await interaction.user.add_roles(guild_miembro)
                    await interaction.user.edit(nick=found_player.get('Name'))
                    self.bot.registrations[player_name_lower] = {
                        "discord_id": str(interaction.user.id),
                        "albion_id": albion_id_jugador
                    }
                    await interaction.followup.send(f"✅ ¡Bienvenido, **{found_player.get('Name')}**! Se te ha asignado el rol de miembro y tu apodo ha sido actualizado.")
                else:
                    await interaction.followup.send("❌ Error: No se encontró el rol de miembro. Verifica el ID del rol en la configuración del bot.")
                return

            if ally_id_jugador == self.ally_id:
                ally_miembro = interaction.guild.get_role(self.ally_role_id)
                if ally_miembro:
                    await interaction.user.add_roles(ally_miembro)
                    await interaction.user.edit(nick=found_player.get('Name'))
                    self.bot.registrations[player_name_lower] = {
                        "discord_id": str(interaction.user.id),
                        "albion_id": albion_id_jugador
                    }
                    await interaction.followup.send(f"✅ ¡Bienvenido, **{found_player.get('Name')}**! Eres de un gremio aliado, se te ha asignado el rol de aliado y tu apodo ha sido actualizado.")
                else:
                    await interaction.followup.send("❌ Error: No se encontró el rol de aliado. Verifica el ID del rol en la configuración del bot.")
                return

            await interaction.followup.send(f"❌ El jugador **{found_player.get('Name')}** no pertenece a tu gremio ni a la alianza.")
                
        except aiohttp.ClientError:
            await interaction.followup.send("❌ Error al conectar con la API de Albion Online. Inténtalo de nuevo más tarde.")
        except discord.errors.Forbidden:
            await interaction.followup.send(
                "❌ El bot no tiene los permisos necesarios para asignar roles o cambiar apodos. "
                "Asegúrate de que su rol esté más arriba que el rol de miembro y aliado en la jerarquía."
            )
        except Exception as e:
            print(f"Error inesperado en /register: {e}")
            await interaction.followup.send("❌ Ocurrió un error inesperado al procesar tu solicitud.")

async def setup(bot: commands.Bot):
    await bot.add_cog(MemberRegistration(bot))