import discord
from discord.ext import commands
from discord import app_commands
import datetime
import os

NODO_ROLES_ID = [int(role_id) for role_id in os.environ.get("NODO_ROLES_ID").split(',')]

def check_allowed_roles(interaction: discord.Interaction) -> bool:
    if interaction.guild is None:
        return False
    user_role_ids = {role.id for role in interaction.user.roles}
    return any(role_id in user_role_ids for role_id in NODO_ROLES_ID)

nombres_de_mapas = [
    "Scuttlesink Marsh", "Everwinter Incline", "Timbertop Escarp", "Timberslope Bridge",
    "Swiftsands Chaparral", "Greenshore Bay", "Meltwater Channel", "Drownfield Sink",
    "Citadel of Ash", "Glacierfall Pass", "Whitepeak Tundra", "Stonemouth Southbluff",
    "Whitewall Pass", "Eye of the Forest", "Eldersleep", "Thunderrock Draw",
    "Flammog Desolation", "Glacierfall Fissure", "Unhallowed Cloister", "Sandmount Ascent",
    "Deathreach Priory", "Highstone Loch", "Redtree Enclave", "Black Monastery",
    "Sunkenbough Spring", "Darkbough Snag", "Rivercopse Fount", "Wailing Bulwark",
    "Sunfang Dawn", "Parchsand Drought", "Murdergulch Divide", "Murdergulch Ravine",
    "Razorrock Gulch", "Avalanche Incline", "Daemonium Keep", "Whitebank Ridge",
    "Deepwood Pines", "Floatshoal Bight", "Meltwater Sump", "Shaleheath Steep",
    "Everwinter Passage", "Everwinter Expanse", "Timbertop Wood", "Wetgrave Swale",
    "Wetgrave Marsh", "Timberslope Grove", "Swiftsands Basin", "Skullmarsh Upper",
    "Giantweald Edge", "Drybasin Oasis", "Slakesands Mesa", "Munten Fell",
    "Hightree Isle", "Hightree Hillock", "Willowshade Hills", "Timberscar Copse",
    "Drownfield Quag", "Skysand Ridge", "Everwinter Gap", "Glacierfall Cross",
    "Glacierfall Valley", "Whitepeak Spring", "Springsump Melt", "Southgrove Thicket",
    "Sunstrand Quicksands", "Frostspring Volcano", "Whitewall Ridge", "Runnelvein Sink",
    "Deepwood Copse", "Giantweald Glade", "Skylake Hinterlands", "Iceburn Cliffs",
    "Iceburn Tundra", "Willowshade Sink", "Widemoor Fen", "Twinchannel Narrows",
    "Westweald Shore", "Sandmount Desert", "Sandrift Dunes", "Farshore Drylands",
    "Sandrift Fringe", "Farshore Cape", "Highstone Mound", "Frostseep Crevasse",
    "Longfen Veins", "Greenhollow Copse", "Battlebrae Meadow", "Windgrass Terrace",
    "Gravemound Knoll", "Gravemound Cliffs", "Deathwisp Sink", "Deathwisp Bog",
    "Sunkenbough Woods", "Rivercopse Curve", "Driftwood Hollow", "Rivercopse Path",
    "Sunfang Cliffs", "Sunfang Wasteland", "Thunderrock Ascent", "Thunderrock Upland",
    "Murdergulch Trail", "Razorrock Chasm", "Razorrock Verge", "Razorrock Bank",
    "Highstone Plateau", "Battlebrae Grassland", "Firesink Trench", "Whitecliff Expanse",
    "Dryvein End", "Thirstwater Gully", "Dryvein Confluence"
]
opciones_recursos = ["mineral", "madera", "cuero", "algodón"]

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

def limpiar_nodos_expirados(nodos):
    ahora = datetime.datetime.now()
    return [nodo for nodo in nodos if datetime.datetime.fromisoformat(nodo['tiempo_desbloqueo']) > ahora]

async def mapa_autocompletar(interaction: discord.Interaction, current: str):
    return [
        app_commands.Choice(name=mapa, value=mapa)
        for mapa in nombres_de_mapas if current.lower() in mapa.lower()
    ][:25]

async def recurso_autocompletar(interaction: discord.Interaction, current: str):
    return [
        app_commands.Choice(name=recurso, value=recurso)
        for recurso in opciones_recursos if current.lower() in recurso.lower()
    ][:25]

class NodeManagement(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name='add_node', description='Añade un nodo de recurso especial.')
    @app_commands.autocomplete(mapa=mapa_autocompletar, recurso=recurso_autocompletar)
    @app_commands.choices(tier=[
        app_commands.Choice(name='7.4', value='7.4'),
        app_commands.Choice(name='8.4', value='8.4'),
    ])
    @app_commands.check(check_allowed_roles)
    async def add_node_slash(self, interaction: discord.Interaction, mapa: str, tier: str, tiempo_restante: str, recurso: str):
        tiempo_delta = parsear_tiempo(tiempo_restante)
        if not tiempo_delta:
            await interaction.response.send_message("❌ Formato de tiempo inválido. Usa '1h 30m', '15m', etc.", ephemeral=True)
            return
        if recurso.lower() not in opciones_recursos:
            await interaction.response.send_message(f"❌ Recurso inválido. Opciones válidas: {', '.join(opciones_recursos)}", ephemeral=True)
            return
        tiempo_desbloqueo = datetime.datetime.now() + tiempo_delta
        nuevo_nodo = {
            'mapa': mapa,
            'tier': tier,
            'tiempo_desbloqueo': tiempo_desbloqueo.isoformat(),
            'recurso': recurso.lower()
        }
        self.bot.nodes_registered.append(nuevo_nodo)
        await interaction.response.send_message(
            f"✅ Nodo de *{tier}* en *{mapa}* (Recurso: {recurso.capitalize()}) registrado. Se desbloquea a las *{tiempo_desbloqueo.strftime('%H:%M:%S del %d-%m-%Y')}*."
        )

    @app_commands.command(name='show_node', description='Muestra todos los nodos registrados.')
    @app_commands.check(check_allowed_roles)
    async def show_node_slash(self, interaction: discord.Interaction):
        self.bot.nodes_registered = limpiar_nodos_expirados(self.bot.nodes_registered)
        if not self.bot.nodes_registered:
            await interaction.response.send_message("⚠️ No hay nodos registrados actualmente.", ephemeral=True)
            return
        nodos_ordenados = sorted(self.bot.nodes_registered, key=lambda x: datetime.datetime.fromisoformat(x['tiempo_desbloqueo']))
        embed = discord.Embed(
            title="📦 Nodos de Recursos Especiales",
            description="Listado de nodos activos, ordenados por tiempo restante.",
            color=discord.Color.blurple()
        )
        for i, nodo in enumerate(nodos_ordenados):
            tiempo_desbloqueo_local = datetime.datetime.fromisoformat(nodo['tiempo_desbloqueo'])
            recurso = nodo.get('recurso', 'Desconocido').capitalize()
            unix_timestamp = int(tiempo_desbloqueo_local.timestamp())
            
            tiempo_relativo_str = f"<t:{unix_timestamp}:R>"
            
            embed.add_field(
                name=f"#{i} 🗺️ {nodo['mapa']} | Tier {nodo['tier']} | Recurso: {recurso}",
                value=f"⏳ Desbloqueo: {tiempo_relativo_str}",
                inline=False
            )
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="delete_node_index", description="Borra un nodo por índice (usa /consultar_nodos para ver los índices).")
    @app_commands.check(check_allowed_roles)
    async def delete_node_index_slash(self, interaction: discord.Interaction, indice: int):
        self.bot.nodes_registered = limpiar_nodos_expirados(self.bot.nodes_registered)
        if 0 <= indice < len(self.bot.nodes_registered):
            nodo_eliminado = self.bot.nodes_registered.pop(indice)
            await interaction.response.send_message(
                f"🗑️ Nodo eliminado: {nodo_eliminado['mapa']} - Tier {nodo_eliminado['tier']} ({nodo_eliminado['recurso'].capitalize()})",
                ephemeral=True
            )
        else:
            await interaction.response.send_message("❌ Índice inválido.", ephemeral=True)

    @app_commands.command(name="delete_node", description="Borra un nodo específico usando mapa, tier y recurso.")
    @app_commands.autocomplete(mapa=mapa_autocompletar, recurso=recurso_autocompletar)
    @app_commands.choices(tier=[
        app_commands.Choice(name='7.4', value='7.4'),
        app_commands.Choice(name='8.4', value='8.4'),
    ])
    @app_commands.check(check_allowed_roles)
    async def delete_node_slash(self, interaction: discord.Interaction, mapa: str, tier: str, recurso: str):
        self.bot.nodes_registered = limpiar_nodos_expirados(self.bot.nodes_registered)
        for nodo in self.bot.nodes_registered:
            if (
                nodo['mapa'].lower() == mapa.lower() and
                nodo['tier'] == tier and
                nodo['recurso'].lower() == recurso.lower()
            ):
                self.bot.nodes_registered.remove(nodo)
                await interaction.response.send_message(
                    f"🗑️ Nodo eliminado: {mapa} - Tier {tier} ({recurso.capitalize()})",
                    ephemeral=True
                )
                return
        await interaction.response.send_message("❌ No se encontró un nodo que coincida con esos datos.", ephemeral=True)

    @app_commands.command(name="delete_all_nodes", description="Elimina todos los nodos registrados.")
    @app_commands.check(check_allowed_roles)
    async def delete_all_nodes_slash(self, interaction: discord.Interaction):
        self.bot.nodes_registered = []
        await interaction.response.send_message("🗑️ Todos los nodos han sido eliminados.", ephemeral=True)

async def setup(bot: commands.Bot):
    await bot.add_cog(NodeManagement(bot))