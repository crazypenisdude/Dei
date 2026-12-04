# ================================================================== part4: reports, tickets, ship,
# mute, case lookup, uwuify, send, more games, casual mention replies.
# Loaded by main.py via exec(), sharing its globals (client, discord, app_commands,
# pkey, load_json_file, save_json_file, get_storage_channel, log_mod_action, etc.)

# ---------------------------------------------------------------- verify platform config
@app_commands.command(name="verifyplatform", description="Change what platform /verifypanel asks members to submit")
@app_commands.describe(
    label="Display name, e.g. Instagram, Twitter, Snapchat",
    placeholder="Example shown in the input box, e.g. @yourname",
    url_template="Optional link template with {handle} in it, e.g. https://instagram.com/{handle}",
)
@app_commands.checks.has_permissions(administrator=True)
async def verifyplatform(
    interaction: discord.Interaction,
    label: str,
    placeholder: str = "@yourname",
    url_template: Optional[str] = "",
):
    verify_platform_config[str(interaction.guild_id)] = {
        "label": label,
        "placeholder": placeholder,
        "url_template": url_template or "",
    }
    save_json_file(VERIFY_PLATFORM_FILE, verify_platform_config)
    await interaction.response.send_message(f"Verification now asks for a **{label}** username.", ephemeral=True)


@verifyplatform.error
async def verifyplatform_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    if isinstance(error, app_commands.MissingPermissions):
        await interaction.response.send_message("You need Administrator to do that.", ephemeral=True)
    else:
        print(f"/verifyplatform error: {error}")


client.tree.add_command(verifyplatform)


# ---------------------------------------------------------------- report system
REPORT_CHANNEL_FILE = "report_channel.json"
report_channel_config: dict = load_json_file(REPORT_CHANNEL_FILE, {})  # "guild_id" -> channel_id


@app_commands.command(name="setreportchannel", description="Set where /report submissions get sent")
@app_commands.describe(channel="Where reports should go (ideally a private staff channel)")
@app_commands.checks.has_permissions(administrator=True)
async def setreportchannel(interaction: discord.Interaction, channel: discord.TextChannel):
    report_channel_config[str(interaction.guild_id)] = channel.id
    save_json_file(REPORT_CHANNEL_FILE, report_channel_config)
    await interaction.response.send_message(f"Reports will now go to {channel.mention}.", ephemeral=True)


@setreportchannel.error
async def setreportchannel_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    if isinstance(error, app_commands.MissingPermissions):
        await interaction.response.send_message("You need Administrator to do that.", ephemeral=True)
    else:
        print(f"/setreportchannel error: {error}")


client.tree.add_command(setreportchannel)


@client.tree.command(name="report", description="Privately report a member or an issue to staff")
@app_commands.describe(
    user="Who you're reporting (optional)",
    category="What kind of issue this is",
    details="Describe what happened",
    evidence="A screenshot or file, if you have one",
)
@app_commands.choices(
    category=[
        app_commands.Choice(name="Harassment", value="Harassment"),
        app_commands.Choice(name="Spam", value="Spam"),
        app_commands.Choice(name="NSFW content", value="NSFW content"),
        app_commands.Choice(name="Scam / phishing", value="Scam / phishing"),
        app_commands.Choice(name="Other", value="Other"),
    ]
)
async def report_cmd(
    interaction: discord.Interaction,
    category: app_commands.Choice[str],
    details: str,
    user: Optional[discord.Member] = None,
    evidence: Optional[discord.Attachment] = None,
):
    channel_id = report_channel_config.get(str(interaction.guild_id))
    if not channel_id:
        await interaction.response.send_message(
            "Reports aren't set up yet — ask an admin to run /setreportchannel.", ephemeral=True
        )
        return
    channel = client.get_channel(channel_id) or await client.fetch_channel(channel_id)

    embed = discord.Embed(title=f"🚩 Report: {category.value}", description=details, color=discord.Color.red())
    embed.add_field(name="Reported by", value=f"{interaction.user.mention} ({interaction.user})", inline=False)
    if user:
        embed.add_field(name="About", value=f"{user.mention} ({user})", inline=False)
    embed.timestamp = discord.utils.utcnow()
    if evidence and (evidence.content_type or "").startswith("image/"):
        embed.set_image(url=evidence.url)

    try:
        await channel.send(embed=embed, file=await evidence.to_file() if evidence and not (evidence.content_type or "").startswith("image/") else None)
    except discord.HTTPException:
        pass
    await interaction.response.send_message("Thanks — your report has been sent to the staff team.", ephemeral=True)


# ---------------------------------------------------------------- ship
@client.tree.command(name="ship", description="See how compatible two members are (just for fun)")
@app_commands.describe(user1="First member", user2="Second member (defaults to you)")
async def ship_cmd(interaction: discord.Interaction, user1: discord.Member, user2: Optional[discord.Member] = None):
    partner = user2 or interaction.user
    seed = "-".join(sorted([str(user1.id), str(partner.id)]))
    percent = sum(ord(c) for c in seed) % 101

    if percent >= 90:
        verdict = "soulmates 💞"
    elif percent >= 70:
        verdict = "a great match 💘"
    elif percent >= 40:
        verdict = "worth a shot 🤔"
    elif percent >= 15:
        verdict = "better as friends 😅"
    else:
        verdict = "...yikes 💀"

    bar_filled = round(percent / 10)
    bar = "💗" * bar_filled + "🤍" * (10 - bar_filled)
    name = "".join([user1.display_name[: len(user1.display_name) // 2], partner.display_name[len(partner.display_name) // 2:]])

    embed = discord.Embed(title=f"{user1.display_name} 💕 {partner.display_name}", color=discord.Color.pink())
    embed.add_field(name=f"{percent}% — {verdict}", value=bar, inline=False)
    embed.add_field(name="Ship name", value=name, inline=False)
    await interaction.response.send_message(embed=embed)


# ---------------------------------------------------------------- mute (role-based fallback)
MUTE_ROLE_FILE = "mute_role.json"
mute_role_config: dict = load_json_file(MUTE_ROLE_FILE, {})  # "guild_id" -> role_id


@app_commands.command(name="muteroleset", description="Choose the role /mute hands out")
@app_commands.describe(role="A role with no Send Messages permission anywhere")
@app_commands.checks.has_permissions(administrator=True)
async def muteroleset(interaction: discord.Interaction, role: discord.Role):
    mute_role_config[str(interaction.guild_id)] = role.id
    save_json_file(MUTE_ROLE_FILE, mute_role_config)
    await interaction.response.send_message(f"{role.mention} will now be used by /mute.", ephemeral=True)


@muteroleset.error
async def muteroleset_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    if isinstance(error, app_commands.MissingPermissions):
        await interaction.response.send_message("You need Administrator to do that.", ephemeral=True)
    else:
        print(f"/muteroleset error: {error}")


client.tree.add_command(muteroleset)


@client.tree.command(name="mute", description="Mute a member using the configured mute role (not Discord timeout)")
@app_commands.describe(user="Who to mute", minutes="Auto-unmute after this many minutes (optional)", reason="Why")
@app_commands.checks.has_permissions(moderate_members=True)
async def mute_cmd(interaction: discord.Interaction, user: discord.Member, minutes: Optional[app_commands.Range[int, 1, 525600]] = None, reason: Optional[str] = None):
    role_id = mute_role_config.get(str(interaction.guild_id))
    if not role_id:
        await interaction.response.send_message("No mute role set — ask an admin to run /muteroleset first.", ephemeral=True)
        return
    role = interaction.guild.get_role(role_id)
    if not role:
        await interaction.response.send_message("The configured mute role no longer exists.", ephemeral=True)
        return
    try:
        await user.add_roles(role, reason=reason or f"Muted by {interaction.user}")
    except discord.Forbidden:
        await interaction.response.send_message("I don't have permission to add that role.", ephemeral=True)
        return

    case_id = log_mod_action(interaction.guild_id, user.id, "mute", reason, interaction.user)
    msg = f"🔇 Muted {user.mention} (case #{case_id})."
    if minutes:
        msg += f" Auto-unmutes in {minutes} minute(s)."
    await interaction.response.send_message(msg)

    if minutes:
        async def auto_unmute():
            await asyncio.sleep(minutes * 60)
            try:
                await user.remove_roles(role, reason="Mute duration expired")
            except discord.HTTPException:
                pass
        asyncio.create_task(auto_unmute())


@mute_cmd.error
async def mute_cmd_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    if isinstance(error, app_commands.MissingPermissions):
        await interaction.response.send_message("You need Timeout Members to do that.", ephemeral=True)
    else:
        print(f"/mute error: {error}")


@client.tree.command(name="unmute", description="Remove the mute role from a member")
@app_commands.describe(user="Who to unmute")
@app_commands.checks.has_permissions(moderate_members=True)
async def unmute_cmd(interaction: discord.Interaction, user: discord.Member):
    role_id = mute_role_config.get(str(interaction.guild_id))
    role = interaction.guild.get_role(role_id) if role_id else None
    if not role or role not in user.roles:
        await interaction.response.send_message(f"{user.mention} isn't muted.", ephemeral=True)
        return
    try:
        await user.remove_roles(role, reason=f"Unmuted by {interaction.user}")
    except discord.Forbidden:
        await interaction.response.send_message("I don't have permission to remove that role.", ephemeral=True)
        return
    log_mod_action(interaction.guild_id, user.id, "unmute", None, interaction.user)
    await interaction.response.send_message(f"🔊 Unmuted {user.mention}.")


@unmute_cmd.error
async def unmute_cmd_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    if isinstance(error, app_commands.MissingPermissions):
        await interaction.response.send_message("You need Timeout Members to do that.", ephemeral=True)
    else:
        print(f"/unmute error: {error}")


# ---------------------------------------------------------------- case lookup
case_group = app_commands.Group(name="case", description="Look up moderation cases", guild_only=True)


@case_group.command(name="lookup", description="Look up a single moderation case by its number")
@app_commands.describe(case_id="The case number")
@app_commands.checks.has_permissions(kick_members=True)
async def case_lookup(interaction: discord.Interaction, case_id: int):
    entry = case_index.get(f"{interaction.guild_id}:{case_id}")
    if not entry:
        await interaction.response.send_message(f"No case #{case_id} found.", ephemeral=True)
        return
    await interaction.response.send_message(
        f"**Case #{case_id}**\n<@{entry['user_id']}> — **{entry['type']}**\n"
        f"Reason: {entry['reason']}\nBy: {entry['by']}\nAt: {entry['at']}",
        ephemeral=True,
    )


@case_group.error
async def case_group_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    if isinstance(error, app_commands.MissingPermissions):
        await interaction.response.send_message("You need Kick Members to do that.", ephemeral=True)
    else:
        print(f"/case error: {error}")


client.tree.add_command(case_group)


# ---------------------------------------------------------------- uwuify
def uwuify_text(text: str) -> str:
    text = text.replace("r", "w").replace("l", "w").replace("R", "W").replace("L", "W")
    text = text.replace("n", "ny").replace("N", "Ny")
    text = text.replace("ove", "uv")
    faces = ["(・`ω´・)", "(´• ω •`)", ">w<", "^w^", "uwu", "owo"]
    return f"{text} {random.choice(faces)}"


@client.tree.command(name="uwuify", description="uwuify some text")
@app_commands.describe(text="The text to uwuify")
async def uwuify_cmd(interaction: discord.Interaction, text: str):
    await interaction.response.send_message(uwuify_text(text))


# ---------------------------------------------------------------- send
@app_commands.command(name="send", description="Make the bot send a message to a channel")
@app_commands.describe(channel="Where to send it", message="What to send")
@app_commands.checks.has_permissions(administrator=True)
async def send_cmd(interaction: discord.Interaction, channel: discord.TextChannel, message: str):
    try:
        await channel.send(message)
    except discord.Forbidden:
        await interaction.response.send_message("I don't have permission to send there.", ephemeral=True)
        return
    await interaction.response.send_message(f"Sent to {channel.mention}.", ephemeral=True)


@send_cmd.error
async def send_cmd_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    if isinstance(error, app_commands.MissingPermissions):
        await interaction.response.send_message("You need Administrator to do that.", ephemeral=True)
    else:
        print(f"/send error: {error}")


client.tree.add_command(send_cmd)


# ---------------------------------------------------------------- ticket system
TICKET_CONFIG_FILE = "ticket_config.json"
ticket_config: dict = load_json_file(TICKET_CONFIG_FILE, {})  # "guild_id" -> {"category_id", "support_role_id"}


@app_commands.command(name="ticketsetup", description="Configure the ticket system")
@app_commands.describe(category="Category new ticket channels get created under", support_role="Role that can see tickets")
@app_commands.checks.has_permissions(administrator=True)
async def ticketsetup(interaction: discord.Interaction, category: discord.CategoryChannel, support_role: discord.Role):
    ticket_config[str(interaction.guild_id)] = {"category_id": category.id, "support_role_id": support_role.id}
    save_json_file(TICKET_CONFIG_FILE, ticket_config)
    await interaction.response.send_message("Ticket system configured.", ephemeral=True)


@ticketsetup.error
async def ticketsetup_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    if isinstance(error, app_commands.MissingPermissions):
        await interaction.response.send_message("You need Administrator to do that.", ephemeral=True)
    else:
        print(f"/ticketsetup error: {error}")


client.tree.add_command(ticketsetup)


class TicketCloseView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Close Ticket", style=discord.ButtonStyle.danger, custom_id="ticket:close")
    async def close_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Closing this ticket in 5 seconds...")
        await asyncio.sleep(5)
        try:
            await interaction.channel.delete(reason=f"Ticket closed by {interaction.user}")
        except discord.HTTPException:
            pass


class TicketPanelView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Open Ticket", style=discord.ButtonStyle.success, custom_id="ticket_panel:open")
    async def open_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        config = ticket_config.get(str(interaction.guild_id))
        if not config:
            await interaction.response.send_message("Tickets aren't set up yet.", ephemeral=True)
            return
        category = interaction.guild.get_channel(config["category_id"])
        support_role = interaction.guild.get_role(config["support_role_id"])
        if not category:
            await interaction.response.send_message("The configured ticket category no longer exists.", ephemeral=True)
            return

        channel_name = f"ticket-{interaction.user.id}"
        existing = discord.utils.get(category.text_channels, name=channel_name)
        if existing:
            await interaction.response.send_message(f"You already have an open ticket: {existing.mention}", ephemeral=True)
            return

        overwrites = {
            interaction.guild.default_role: discord.PermissionOverwrite(view_channel=False),
            interaction.user: discord.PermissionOverwrite(view_channel=True, send_messages=True),
        }
        if support_role:
            overwrites[support_role] = discord.PermissionOverwrite(view_channel=True, send_messages=True)

        try:
            ticket_channel = await category.create_text_channel(
                channel_name, overwrites=overwrites, reason=f"Ticket opened by {interaction.user}"
            )
        except discord.Forbidden:
            await interaction.response.send_message("I don't have permission to create channels.", ephemeral=True)
            return

        await ticket_channel.send(
            f"{interaction.user.mention}" + (f" {support_role.mention}" if support_role else ""),
            embed=discord.Embed(
                description="Describe your issue — a staff member will be with you soon.",
                color=discord.Color.blurple(),
            ),
            view=TicketCloseView(),
        )
        await interaction.response.send_message(f"Ticket opened: {ticket_channel.mention}", ephemeral=True)


@app_commands.command(name="ticketpanel", description="Post the ticket panel in this channel")
@app_commands.checks.has_permissions(administrator=True)
async def ticketpanel(interaction: discord.Interaction):
    embed = discord.Embed(title="Need help?", description="Click below to open a private ticket.", color=discord.Color.blurple())
    await interaction.channel.send(embed=embed, view=TicketPanelView())
    await interaction.response.send_message("Ticket panel posted.", ephemeral=True)


@ticketpanel.error
async def ticketpanel_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    if isinstance(error, app_commands.MissingPermissions):
        await interaction.response.send_message("You need Administrator to do that.", ephemeral=True)
    else:
        print(f"/ticketpanel error: {error}")


client.tree.add_command(ticketpanel)
client.add_view(TicketPanelView())
client.add_view(TicketCloseView())


# ---------------------------------------------------------------- connect four
active_connect4: dict[int, dict] = {}  # channel_id -> game state

C4_ROWS, C4_COLS = 6, 7


def c4_check_win(board: list[list[str]], piece: str) -> bool:
    for r in range(C4_ROWS):
        for c in range(C4_COLS - 3):
            if all(board[r][c + i] == piece for i in range(4)):
                return True
    for c in range(C4_COLS):
        for r in range(C4_ROWS - 3):
            if all(board[r + i][c] == piece for i in range(4)):
                return True
    for r in range(C4_ROWS - 3):
        for c in range(C4_COLS - 3):
            if all(board[r + i][c + i] == piece for i in range(4)):
                return True
            if all(board[r + 3 - i][c + i] == piece for i in range(4)):
                return True
    return False


def c4_render(board: list[list[str]]) -> str:
    return "\n".join("".join(board[r]) for r in range(C4_ROWS)) + "\n" + "".join(f"{i+1}\u20e3" for i in range(C4_COLS))


class Connect4View(discord.ui.View):
    def __init__(self, player1: discord.abc.User, player2: discord.abc.User, channel_id: int):
        super().__init__(timeout=600)
        self.player1 = player1
        self.player2 = player2
        self.channel_id = channel_id
        self.turn = player1
        for i in range(C4_COLS):
            btn = discord.ui.Button(label=str(i + 1), style=discord.ButtonStyle.secondary, row=i // 4)
            btn.callback = self._make_callback(i)
            self.add_item(btn)

    def _make_callback(self, col: int):
        async def callback(interaction: discord.Interaction):
            if interaction.user.id != self.turn.id:
                await interaction.response.send_message("It's not your turn.", ephemeral=True)
                return
            game = active_connect4.get(self.channel_id)
            if not game:
                return
            board = game["board"]
            row = None
            for r in range(C4_ROWS - 1, -1, -1):
                if board[r][col] == "⚫":
                    row = r
                    break
            if row is None:
                await interaction.response.send_message("That column is full.", ephemeral=True)
                return

            piece = "🔴" if self.turn.id == self.player1.id else "🟡"
            board[row][col] = piece

            if c4_check_win(board, piece):
                del active_connect4[self.channel_id]
                for child in self.children:
                    child.disabled = True
                await interaction.response.edit_message(content=f"{c4_render(board)}\n\n🎉 {self.turn.mention} wins!", view=self)
                return
            if all(board[0][c] != "⚫" for c in range(C4_COLS)):
                del active_connect4[self.channel_id]
                for child in self.children:
                    child.disabled = True
                await interaction.response.edit_message(content=f"{c4_render(board)}\n\nIt's a draw!", view=self)
                return

            self.turn = self.player2 if self.turn.id == self.player1.id else self.player1
            await interaction.response.edit_message(
                content=f"{c4_render(board)}\n\n{self.turn.mention}'s turn ({'🔴' if self.turn.id == self.player1.id else '🟡'})",
                view=self,
            )

        return callback


@client.tree.command(name="connect4", description="Play Connect 4 against another member")
@app_commands.describe(opponent="Who to play against")
async def connect4_cmd(interaction: discord.Interaction, opponent: discord.Member):
    if opponent.bot or opponent.id == interaction.user.id:
        await interaction.response.send_message("Pick a real opponent who isn't yourself or a bot.", ephemeral=True)
        return
    if interaction.channel_id in active_connect4:
        await interaction.response.send_message("There's already a Connect 4 game running in this channel.", ephemeral=True)
        return
    board = [["⚫"] * C4_COLS for _ in range(C4_ROWS)]
    active_connect4[interaction.channel_id] = {"board": board}
    view = Connect4View(interaction.user, opponent, interaction.channel_id)
    await interaction.response.send_message(
        f"{c4_render(board)}\n\n{interaction.user.mention}'s turn (🔴)", view=view
    )


# ---------------------------------------------------------------- wordle
WORDLE_WORDS = ["apple", "beach", "chair", "dance", "eagle", "flame", "grape", "house", "input", "joker", "knife", "lemon", "mango", "night", "ocean"]
active_wordle: dict[int, dict] = {}  # channel_id -> {"word", "attempts"}


def wordle_feedback(guess: str, word: str) -> str:
    result = []
    for i, c in enumerate(guess):
        if c == word[i]:
            result.append("🟩")
        elif c in word:
            result.append("🟨")
        else:
            result.append("⬛")
    return "".join(result)


@client.tree.command(name="wordle", description="Start a 5-letter word guessing game in this channel")
async def wordle_start(interaction: discord.Interaction):
    if interaction.channel_id in active_wordle:
        await interaction.response.send_message("There's already a Wordle game running here.", ephemeral=True)
        return
    active_wordle[interaction.channel_id] = {"word": random.choice(WORDLE_WORDS), "attempts": 0}
    await interaction.response.send_message("🟩 Wordle started! Type a 5-letter word guess in chat. 6 tries.")


async def wordle_listener(message: discord.Message):
    game = active_wordle.get(message.channel.id)
    if not game or message.author.bot:
        return
    guess = message.content.strip().lower()
    if len(guess) != 5 or not guess.isalpha():
        return

    game["attempts"] += 1
    feedback = wordle_feedback(guess, game["word"])
    if guess == game["word"]:
        del active_wordle[message.channel.id]
        add_balance(message.guild.id, message.author.id, 40)
        await message.channel.send(f"{feedback}\n🎉 {message.author.mention} got it — **{game['word']}**! +40 coins.")
    elif game["attempts"] >= 6:
        word = game["word"]
        del active_wordle[message.channel.id]
        await message.channel.send(f"{feedback}\n💀 Out of tries! The word was **{word}**.")
    else:
        await message.channel.send(f"{feedback} ({game['attempts']}/6)")


# ---------------------------------------------------------------- casual mention replies ("talk like a kid")
# NOTE: these are scripted, randomly-picked canned replies — not real AI conversation.
# Genuine dynamic conversation would need hooking up an LLM API (OpenAI/Anthropic/etc),
# which needs its own API key and has an ongoing cost per message. This is a lighter,
# free alternative: when someone @mentions the bot directly (not as part of a slash
# command), it picks a casual, kid-like reply at random.
CASUAL_REPLIES = [
        "wahh helo", "uh uhm ;-;", "i dunno", "wha", "tru",
    "kawai", " '_'", "wah", "fuk of", " ⩌﹏⩌",
    "(｡· ⩊ ·｡) ?", "hehe", "for realzies", "oki", "໒꒰ྀིっ˕ -｡꒱ྀི১",
    "HATE u", "wat u want>:/", "lolzers",
]


async def casual_mention_listener(message: discord.Message):
    if message.author.bot or not message.guild:
        return
    if client.user not in message.mentions:
        return
    # Don't reply to messages that are clearly slash-command-adjacent or empty after the mention.
    stripped = message.content.replace(f"<@{client.user.id}>", "").replace(f"<@!{client.user.id}>", "").strip()
    if not stripped:
        return
    try:
        await message.channel.send(random.choice(CASUAL_REPLIES))
    except discord.HTTPException:
        pass


# ---------------------------------------------------------------- hook everything into on_message
_prior_on_message_p4 = client.on_message


async def _safe_call_p4(coro_func, message: discord.Message, label: str):
    try:
        await coro_func(message)
    except Exception as e:
        print(f"[{label}] on_message listener error: {e}")


async def _part4_on_message(message: discord.Message):
    await _safe_call_p4(_prior_on_message_p4, message, "part3/prior")
    await _safe_call_p4(wordle_listener, message, "wordle")
    await _safe_call_p4(casual_mention_listener, message, "casual_mention")


client.on_message = _part4_on_message
