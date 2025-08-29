import discord
from discord.ext import commands
from discord import app_commands
import asyncio
import re
import os
import datetime
import aiohttp
import random

ADMIN_ROLE_ID = int(os.environ.get("ADMIN_ROLE_ID"))

def is_admin_role(interaction: discord.Interaction) -> bool:
    if interaction.guild is None:
        return False
    return any(role.id == ADMIN_ROLE_ID for role in interaction.user.roles)

async def remove_role_after_delay(member: discord.Member, role: discord.Role, delay_seconds: int):
    await asyncio.sleep(delay_seconds)
    if member and role:
        try:
            await member.remove_roles(role)
            print(f"Rol '{role.name}' removido de {member.display_name} después de {delay_seconds} segundos.")
        except discord.Forbidden:
            print(f"No se pudo remover el rol '{role.name}' de {member.display_name}.")
        except Exception as e:
            print(f"Error al remover el rol: {e}")

def parsear_tiempo(tiempo_str):
    partes = tiempo_str.lower().split()
    total_segundos = 0
    for parte in partes:
        if 'h' in parte:
            try:
                horas = int(parte.replace('h', ''))
                total_segundos += horas * 3600
            except ValueError:
                return None
        elif 'm' in parte:
            try:
                minutos = int(parte.replace('m', ''))
                total_segundos += minutos * 60
            except ValueError:
                return None
        elif 's' in parte:
            try:
                segundos = int(parte.replace('s', ''))
                total_segundos += segundos
            except ValueError:
                return None
    return datetime.timedelta(seconds=total_segundos) if total_segundos > 0 else None

class AdminCommands(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="show_registrations", description="Muestra la lista de todos los jugadores registrados.")
    @app_commands.check(is_admin_role)
    async def show_registrations(self, interaction: discord.Interaction):
        if not self.bot.registrations:
            await interaction.response.send_message("No hay jugadores registrados.", ephemeral=True)
            return

        embed = discord.Embed(
            title="Lista de Jugadores Registrados",
            description="Aquí están todos los jugadores que se han registrado con el bot.",
            color=discord.Color.blue()
        )
        for player_name, info in self.bot.registrations.items():
            user = await self.bot.fetch_user(info["discord_id"])
            embed.add_field(name=f"🎮 {player_name}", value=f"Discord: {user.mention}", inline=False)
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="add_registration", description="Agrega manualmente un miembro de gremio a la lista de registros.")
    @app_commands.describe(member="El miembro de Discord.", player_name="El nombre del jugador de Albion Online.")
    @app_commands.check(is_admin_role)
    async def add_registration(self, interaction: discord.Interaction, member: discord.Member, player_name: str):
        await interaction.response.defer(thinking=True, ephemeral=True)
        player_name_lower = player_name.lower()

        try:
            if str(member.id) in [info.get("discord_id") for info in self.bot.registrations.values()]:
                await interaction.followup.send(f"⚠️ El usuario {member.mention} ya está registrado.", ephemeral=True)
                return

            if player_name_lower in self.bot.registrations:
                await interaction.followup.send(f"❌ El nombre de jugador '{player_name}' ya ha sido registrado. Por favor, contacta a un administrador si crees que es un error.")
                return

            url_player = f"https://gameinfo.albiononline.com/api/gameinfo/search?q={player_name}"
            async with aiohttp.ClientSession() as session:
                async with session.get(url_player) as response:
                    data = await response.json()
            
            if not data or not data.get("players"):
                await interaction.followup.send("❌ Jugador de Albion no encontrado. Revisa que el nombre esté escrito correctamente.")
                return
            
            found_player = data["players"][0]
            albion_id_jugador = found_player["Id"]
            
            if found_player.get("GuildId") == self.bot.albion_guild_id:
                self.bot.registrations[player_name_lower] = {
                    "discord_id": str(member.id),
                    "albion_id": albion_id_jugador
                }
                self.bot.save_data()
                await interaction.followup.send(f"✅ Registro manual exitoso: Se ha añadido a **{player_name}** para el miembro {member.mention}.")
            else:
                await interaction.followup.send("❌ El jugador no pertenece a tu gremio.")

        except Exception as e:
            print(f"Error inesperado en /add_registration: {e}")
            await interaction.followup.send(f"❌ Ocurrió un error inesperado al procesar la solicitud: {e}", ephemeral=True)

    @app_commands.command(name="burro", description="Asigna el rol '1378216315441119293' temporalmente a un miembro al azar.")
    @app_commands.describe(tiempo="Duración del rol (ej: 1h 30m, 2h, 15m).")
    @app_commands.check(is_admin_role)
    async def burro(self, interaction: discord.Interaction, tiempo: str):
        await interaction.response.defer(thinking=True, ephemeral=True)

        try:
            rol_id = 1378216315441119293
            rol = interaction.guild.get_role(rol_id)
            
            if rol is None:
                await interaction.followup.send("❌ No se encontró el rol. Verifica que el ID sea correcto.", ephemeral=True)
                return

            miembros = [m for m in interaction.guild.members if not m.bot and rol not in m.roles]
            
            if not miembros:
                await interaction.followup.send("❌ No hay miembros elegibles para asignar el rol.", ephemeral=True)
                return
            
            member = random.choice(miembros)
            
            tiempo_delta = parsear_tiempo(tiempo)
            if not tiempo_delta:
                await interaction.followup.send(
                    "❌ Formato de tiempo inválido. Usa 'h' para horas, 'm' para minutos y 's' para segundos. Ej: `1h 30m`.",
                    ephemeral=True
                )
                return

            await member.add_roles(rol)
            
            embed = discord.Embed(
                title="✅ Rol Asignado Aleatoriamente",
                description=f"El rol {rol.mention} ha sido asignado a {member.mention} por {tiempo}.",
                color=discord.Color.green()
            )
            await interaction.followup.send(embed=embed)
            
            asyncio.create_task(remove_role_after_delay(member, rol, tiempo_delta.total_seconds()))

        except discord.Forbidden:
            await interaction.followup.send(
                "❌ No tengo los permisos necesarios para asignar ese rol. Asegúrate de que mi rol esté por encima del rol que quiero asignar en la jerarquía.",
                ephemeral=True
            )
        except Exception as e:
            await interaction.followup.send(f"❌ Ocurrió un error inesperado: {e}", ephemeral=True)

async def setup(bot: commands.Bot):
    await bot.add_cog(AdminCommands(bot))