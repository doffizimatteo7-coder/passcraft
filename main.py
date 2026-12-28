import discord
from discord.ext import commands
from discord import app_commands
import json, random, os, asyncio

TOKEN = os.getenv("TOKEN")

intents = discord.Intents.default()
intents.members = True
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

try:
    with open("data.json") as f: data = json.load(f)
except:
    data = {"users": {}}

def save():
    with open("data.json","w") as f: json.dump(data, f)

def get_user(uid):
    uid = str(uid)
    if uid not in data["users"]:
        data["users"][uid] = {"coin": 100, "xp": 0, "level": 1, "msg": 0, "flip_win": 0, "slot_play": 0, "missioni": {}}
    return data["users"][uid]

def is_staff(interaction):
    # Staff = ha ruolo Staff o ha permesso Amministratore
    if interaction.user.guild_permissions.administrator: return True
    for r in interaction.user.roles:
        if r.name.lower() in ["staff","admin","owner","founder"]: return True
    return False

@bot.event
async def on_ready():
    print(f"Online come {bot.user}")
    await bot.tree.sync()

@bot.event
async def on_message(message):
    if message.author.bot: return
    u = get_user(message.author.id)
    u["msg"] += 1
    u["xp"] += 2
    # Livello: 200 XP = 1 livello
    nuovo = u["xp"] // 200 + 1
    if nuovo > u["level"]:
        u["level"] = nuovo
        u["coin"] += 100
        await message.channel.send(f"🎉 {message.author.mention} LEVEL UP! Ora sei Livello {nuovo} Battlepass! +100 Coin")
    # Missione 50 messaggi
    if u["msg"] >= 50 and "msg50" not in u["missioni"]:
        u["missioni"]["msg50"] = True
        u["xp"] += 100; u["coin"] += 50
        await message.channel.send(f"✅ {message.author.mention} Missione completata: Scrivi 50 messaggi! +100 XP +50 Coin")
    save()
    await bot.process_commands(message)

# --- ECONOMIA ---
@bot.tree.command(name="balance", description="Vedi i tuoi Coin e XP")
async def balance(interaction: discord.Interaction):
    u = get_user(interaction.user.id)
    e = discord.Embed(title="💰 BALANCE", color=0x8b5cf6)
    e.add_field(name="Coin", value=f"{u['coin']} 🪙")
    e.add_field(name="XP", value=f"{u['xp']}")
    e.add_field(name="Livello", value=f"{u['level']}")
    await interaction.response.send_message(embed=e)

@bot.tree.command(name="pay", description="Paga un amico")
@app_commands.describe(utente="Chi vuoi pagare", importo="Quanti coin")
async def pay(interaction: discord.Interaction, utente: discord.Member, importo: int):
    s = get_user(interaction.user.id); r = get_user(utente.id)
    if importo <= 0 or s["coin"] < importo:
        return await interaction.response.send_message("Non hai abbastanza Coin!", ephemeral=True)
    s["coin"] -= importo; r["coin"] += importo; save()
    await interaction.response.send_message(f"✅ {interaction.user.mention} ha pagato {importo} 🪙 a {utente.mention}")

@bot.tree.command(name="flip", description="Scommetti testa o croce")
@app_commands.describe(scelta="testa o croce", puntata="Quanti coin")
@app_commands.choices(scelta=[app_commands.Choice(name="testa", value="testa"), app_commands.Choice(name="croce", value="croce")])
async def flip(interaction: discord.Interaction, scelta: str, puntata: int):
    u = get_user(interaction.user.id)
    if puntata <= 0 or u["coin"] < puntata:
        return await interaction.response.send_message("Non hai abbastanza Coin!", ephemeral=True)
    ris = random.choice(["testa","croce"])
    if ris == scelta:
        u["coin"] += puntata; u["xp"] += 20; u["flip_win"] += 1
        msg = f"🎉 È uscito {ris}! VINTO +{puntata} 🪙 +20 XP"
        if u["flip_win"] == 3 and "flip3" not in u["missioni"]:
            u["missioni"]["flip3"] = True; u["xp"] += 80
            msg += "\n✅ Missione: Vinci 3 Flip! +80 XP"
    else:
        u["coin"] -= puntata; msg = f"😭 È uscito {ris}! PERSO -{puntata} 🪙"
    save(); await interaction.response.send_message(msg)

@bot.tree.command(name="slot", description="Slot machine")
@app_commands.describe(puntata="Quanti coin")
async def slot(interaction: discord.Interaction, puntata: int):
    u = get_user(interaction.user.id)
    if puntata <= 0 or u["coin"] < puntata:
        return await interaction.response.send_message("Non hai abbastanza Coin!", ephemeral=True)
    simboli = ["🍒","🍋","💎","🔥","⭐","🎮"]
    r = [random.choice(simboli) for _ in range(3)]
    u["slot_play"] += 1
    testo = " | ".join(r)
    if r[0]==r[1]==r[2]:
        v = puntata*5; u["coin"] += v; u["xp"] += 50
        msg = f"🎰 {testo}\n💎 JACKPOT! +{v} 🪙 +50 XP"
    elif r[0]==r[1] or r[1]==r[2] or r[0]==r[2]:
        v = puntata*2; u["coin"] += v; msg = f"🎰 {testo}\n✅ +{v} 🪙"
    else:
        u["coin"] -= puntata; msg = f"🎰 {testo}\n❌ Perso -{puntata} 🪙"
    if u["slot_play"] >= 5 and "slot5" not in u["missioni"]:
        u["missioni"]["slot5"] = True; u["xp"] += 80; msg += "\n✅ Missione: Gioca 5 Slot! +80 XP"
    save(); await interaction.response.send_message(msg)

# --- BATTLEPASS / MISSIONI ---
@bot.tree.command(name="battlepass", description="Vedi il tuo Battlepass")
async def battlepass(interaction: discord.Interaction):
    u = get_user(interaction.user.id)
    prossimo = u["level"]*200
    e = discord.Embed(title="🎮 BATTLEPASS NEXUS", color=0x8b5cf6)
    e.add_field(name="Livello", value=f"{u['level']}")
    e.add_field(name="XP", value=f"{u['xp']} / {prossimo}")
    e.add_field(name="Ricompense", value="Lv 5: Ruolo VIP\nLv 10: Grafica Gratis\nLv 20: Sconto 50%", inline=False)
    await interaction.response.send_message(embed=e)

@bot.tree.command(name="missioni", description="Vedi le missioni")
async def missioni(interaction: discord.Interaction):
    u = get_user(interaction.user.id)
    e = discord.Embed(title="📋 MISSIONI NEXUS", color=0x00ff88)
    e.add_field(name="1. Scrivi 50 messaggi", value="✅ Fatta" if "msg50" in u["missioni"] else f"⏳ {u['msg']}/50", inline=False)
    e.add_field(name="2. Vinci 3 Flip", value="✅ Fatta" if "flip3" in u["missioni"] else f"⏳ {u['flip_win']}/3", inline=False)
    e.add_field(name="3. Gioca 5 Slot", value="✅ Fatta" if "slot5" in u["missioni"] else f"⏳ {u['slot_play']}/5", inline=False)
    e.add_field(name="4. Invita 1 amico", value="⏳ Invita 1 amico | +150 XP +100 Coin", inline=False)
    await interaction.response.send_message(embed=e)

@bot.tree.command(name="classifica", description="Top 10 NEXUS")
async def classifica(interaction: discord.Interaction):
    ordinati = sorted(data["users"].items(), key=lambda x: x[1]["xp"], reverse=True)[:10]
    testo = ""
    for i, (uid, u) in enumerate(ordinati, 1):
        try: nome = (await bot.fetch_user(int(uid))).name
        except: nome = "Utente"
        testo += f"**{i}.** {nome} - Lv {u['level']} | {u['xp']} XP | {u['coin']} 🪙\n"
    e = discord.Embed(title="🏆 CLASSIFICA NEXUS", description=testo or "Nessuno ancora!", color=0xffd700)
    await interaction.response.send_message(embed=e)

@bot.tree.command(name="daily", description="Premio giornaliero")
async def daily(interaction: discord.Interaction):
    u = get_user(interaction.user.id)
    u["coin"] += 100; u["xp"] += 30; save()
    await interaction.response.send_message(f"🎁 Daily! +100 🪙 +30 XP")

# --- STAFF ---
@bot.tree.command(name="setup", description="Setup ruoli NEXUS (solo staff)")
async def setup(interaction: discord.Interaction):
    if not is_staff(interaction):
        return await interaction.response.send_message("❌ Solo Staff!", ephemeral=True)
    guild = interaction.guild
    for nome, colore in [("VIP", 0xffd700), ("MVP", 0x8b5cf6), ("Staff", 0xff0000)]:
        if not discord.utils.get(guild.roles, name=nome):
            await guild.create_role(name=nome, colour=discord.Colour(colore))
    await interaction.response.send_message("✅ Setup fatto! Creati ruoli VIP, MVP, Staff")

@bot.tree.command(name="give", description="Dai Coin/XP a qualcuno (solo staff)")
@app_commands.describe(utente="A chi dare", tipo="coin o xp", importo="Quanto")
@app_commands.choices(tipo=[app_commands.Choice(name="coin", value="coin"), app_commands.Choice(name="xp", value="xp")])
async def give(interaction: discord.Interaction, utente: discord.Member, tipo: str, importo: int):
    if not is_staff(interaction):
        return await interaction.response.send_message("❌ Solo Staff!", ephemeral=True)
    u = get_user(utente.id)
    if tipo == "coin": u["coin"] += importo
    else: u["xp"] += importo
    save()
    await interaction.response.send_message(f"✅ Staff {interaction.user.mention} ha dato {importo} {tipo} a {utente.mention}")

@bot.tree.command(name="giveaway", description="Crea un giveaway (solo staff)")
@app_commands.describe(premio="Cosa si vince", secondi="Dopo quanti secondi")
async def giveaway(interaction: discord.Interaction, premio: str, secondi: int = 60):
    if not is_staff(interaction):
        return await interaction.response.send_message("❌ Solo Staff!", ephemeral=True)
    e = discord.Embed(title="🎉 GIVEAWAY NEXUS", description=f"Premio: **{premio}**\nReagisci con 🎉 per partecipare!\nFinisce tra {secondi} secondi!", color=0xff00ff)
    msg = await interaction.response.send_message(embed=e)
    msg = await interaction.original_response()
    await msg.add_reaction("🎉")
    await asyncio.sleep(secondi)
    msg = await interaction.channel.fetch_message(msg.id)
    users = [u async for u in msg.reactions[0].users() if not u.bot]
    if not users:
        return await interaction.channel.send("Nessuno ha partecipato 😭")
    vincitore = random.choice(users)
    await interaction.channel.send(f"🎉 Vince {vincitore.mention} il premio: **{premio}**!")

bot.run(TOKEN)
