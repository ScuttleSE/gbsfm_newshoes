#!/usr/bin/env python

import config
import discord
import gbsfm
import asyncio
import hashlib
import wa
import playing
import socket
import traceback

#Backstop timeout for libraries that don't set one themselves (musicbrainz, coverpy).
#discord.py's own connections are non-blocking and unaffected.
socket.setdefaulttimeout(30)

print(config.discord_application_id)

#Defining Discord client
intents = discord.Intents.default()
intents.members = True
intents.message_content = True
client = discord.Client(intents=intents)

#Run a blocking (DB) function off the event loop so the bot stays responsive
async def run_db(func, *args):
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, func, *args)

#Only one !ytdl at a time; they're slow and use a lot of memory and disk
ytdl_lock = asyncio.Lock()

#Log any error from an event handler, and tell the user instead of going quiet
@client.event
async def on_error(event, *args, **kwargs):
    traceback.print_exc()
    if event == 'on_message' and args:
        try:
            await args[0].channel.send("Sorry, something went wrong with that command.")
        except discord.HTTPException:
            pass

#Waiting for the bot to log in
@client.event
async def on_ready():
    print('Logged in as')
    print(client.user.name)

#Define various triggers and wordlists
#Words that are a command in and of itself
wordlist_stoat_list            = ["!stoats", "!voles", "!weasels", "!watervoles", "!otters", \
                                  "!polecats", "!badgers", "!wolverines", "!ferrets"]
wordlist_roles                 = ["!addrole", "!removerole", "!listroles"]
wordlist_tokens                = ["!givetokens", "!tokens", "!toucans"]
wordlist_jingle                = ["!jingle2"]
wordlist_when                  = ["@when"]
wordlist_wa                    = ["@wa"]
wordlist_vote_list             = ["@v", "@vote"]
wordlist_stream                = ["!newstreampw", "!getstreampw"]
wordlist_comment               = ["@comment"]
wordlist_hitorshit             = ["!hit", "!shit"]
wordlist_youtubedl             = ["!youtube", "!ytdl"]
wordlist_faves                 = ["@fav", "@wuv"]
wordlist_undo                  = ["!undo"]

standalone_wordlist_all        = wordlist_stoat_list + wordlist_roles + wordlist_tokens + wordlist_jingle + wordlist_when + wordlist_wa + wordlist_vote_list + wordlist_stream + wordlist_comment + wordlist_hitorshit + wordlist_youtubedl + wordlist_faves + wordlist_undo

#Triggerwords for add-commands
wordlist_commandtriggers       = ["@a", "@add"]

#Add commands
wordlist_addlist_anyunplayed   = ["anyunplayed", "aup"]
wordlist_addlist_random        = ["random"]
wordlist_addlist_unplayed      = ["unplayed", "up"]
wordlist_addlist_userany       = ["me"]
wordlist_addlist_faves         = ["fav"]
wordlist_addlist_short         = ["sup"]
wordlist_addlist_genre         = ["g", "genre"]

#Various strings and stuff
string_not_authed_response     = 'Not authed!'
list_roles_give_tokens         = ['503240105776119812']
list_roles_play_jingle         = ['503240105776119812']
list_roles_system              = ['503240105776119812', '503250808503009281']
token_response_no_allowed      = 'You are not allowed to give out tokens!'
string_available_roles         = "Currently available roles:\n He/Him - he_him\nShe/Her - she_her\nThey/Them - they_them\nSyntax is \"!addrole he_him\""
string_role_added              = "Role added.\nIf you want to remove a role, use the command !removerole <role>"
string_role_removed            = "Role removed.\nIf you want to add a role, use the command !addrole <role>"
string_unknown_role            = "Unknown role\nIf it is a role you feel should be added, contact an admin"
string_jingle_deny             = "Thou shall not add jingles!"
string_streampw_denied         = "You are not allowed to fiddle with the livestream password! Get an admin to help"

#Check if a string can be converted into a int
def check_int(potential_int):
    try:
        int(potential_int)
        return True
    except ValueError:
        return False

#This is a task that updates the "playing" part of the bot
async def update_playing():
    playing_now = 'NULL'
    playing_prev = 'NULL2'
    await client.wait_until_ready()
    while not client.is_closed():
        nowplaying = await run_db(gbsfm.gbsfm_nowplaying)
        playing_now = nowplaying[2] + " (" + nowplaying[3] + ") - " + nowplaying[1]
        #print ("Query is: ", playing_now)
        #Unless the same song is playing as the last time we checked, change "game"
        if not playing_now == playing_prev:
            playing_prev = playing_now
            displayplaying = discord.Game(name=playing_now)
            await client.change_presence(status=discord.Status.idle, activity=displayplaying)
        #Sleep for 10 seconds, then repeat
        await asyncio.sleep(10)

# ---------- Here we start the event listener

@client.event
async def on_message(message):
    #Debug
    #print(message.content)
    if message.author == client.user: #Don't respond to my own messages
        return
    if str(message.author.id) in config.discord_ignored_ids: #Don't respond to these user ids
        return
    if str(message.channel.id) in config.discord_ignored_channel_ids: #Don't respond to these channel ids
        return

    #Commands must be the whole first word, so "!shitpost" doesn't trigger "!shit"
    words = message.content.split(maxsplit=1)
    cmd = words[0] if words else ''
    args = words[1].strip() if len(words) > 1 else ''

    #Here begins general commandtriggers
    if cmd in wordlist_commandtriggers:
        #If we just got "@a" without anything else, just ignore it
        if not args:
            return
        authbool, user_gbsfmid, user_apikey, user_shortuid, user_longuid = await run_db(gbsfm.gbsfm_isauthed, message.author.id)
        if authbool == 0:
            await message.channel.send(string_not_authed_response)
            return

        #The user is eligible to run commands, set up a few things we may need
        user_longuid = "<@" + str(message.author.id) + ">"
        add_command = args

        add_success = None

        #Add any unplayed song
        if any(add_command == word for word in wordlist_addlist_anyunplayed):
            add_success, str_addmessage, added_songid = await run_db(gbsfm.gbsfm_play, 'aup', user_gbsfmid, user_apikey, user_longuid, 0)

        #Add song from genre
        if add_command[0] == "&":
            add_success, str_addmessage, added_songid = await run_db(gbsfm.gbsfm_play, 'genre', user_gbsfmid, user_apikey, user_longuid, add_command[1:])

        #Add any random song
        if any(add_command == word for word in wordlist_addlist_random):
            add_success, str_addmessage, added_songid = await run_db(gbsfm.gbsfm_play, 'random', user_gbsfmid, user_apikey, user_longuid, 0)

        #Add any unplayed song uploaded by the user
        if any(add_command == word for word in wordlist_addlist_unplayed):
            add_success, str_addmessage, added_songid = await run_db(gbsfm.gbsfm_play, 'unplayed', user_gbsfmid, user_apikey, user_longuid, 0)

        #Add any song uploaded by the user
        if any(add_command == word for word in wordlist_addlist_userany):
            add_success, str_addmessage, added_songid = await run_db(gbsfm.gbsfm_play, 'userany', user_gbsfmid, user_apikey, user_longuid, 0)

        #Add fave
        if any(add_command == word for word in wordlist_addlist_faves):
            add_success, str_addmessage, added_songid = await run_db(gbsfm.gbsfm_play, 'faves', user_gbsfmid, user_apikey, user_longuid, 0)

        #Add album title
        if add_command[0] == "#":
            add_success, str_addmessage, added_songid = await run_db(gbsfm.gbsfm_play, 'album', user_gbsfmid, user_apikey, user_longuid, add_command[1:])

        #Add artist
        if add_command[0] == "/":
            add_success, str_addmessage, added_songid = await run_db(gbsfm.gbsfm_play, 'artist', user_gbsfmid, user_apikey, user_longuid, add_command[1:])

        #Add artistid
        if add_command[0] == "\\":
                add_success, str_addmessage, added_songid = await run_db(gbsfm.gbsfm_play, 'artistid', user_gbsfmid, user_apikey, user_longuid, add_command[1:])

        #Add title
        if add_command[0] == "!":
            add_success, str_addmessage, added_songid = await run_db(gbsfm.gbsfm_play, 'title', user_gbsfmid, user_apikey, user_longuid, add_command[1:])

        #Add user
        if add_command[0] == ":":
            add_success, str_addmessage, added_songid = await run_db(gbsfm.gbsfm_play, 'user', user_gbsfmid, user_apikey, user_longuid, add_command[1:])

        #Add short dong
        if any(add_command == word for word in wordlist_addlist_short):
            add_success, str_addmessage, added_songid = await run_db(gbsfm.gbsfm_play, 'sup', user_gbsfmid, user_apikey, user_longuid, 10)

        #Add by dong id
        if add_command.isnumeric():
            add_success, str_addmessage, added_songid = await run_db(gbsfm.gbsfm_play, 'dongid', user_gbsfmid, user_apikey, user_longuid, add_command)

        #Add another users faves
        if add_command.startswith('<@'):
            add_success, str_addmessage, added_songid = await run_db(gbsfm.gbsfm_play, 'otherfav', user_gbsfmid, user_apikey, user_longuid, add_command)

        #Send response message
        if add_success is None:
            await message.channel.send("Sorry " + user_longuid + ", I don't know that add command.")
        elif add_success == 1:
            msgid = await message.channel.send(str_addmessage)
            await run_db(gbsfm.gbsfm_add_botmessage, msgid.id, added_songid)
        else:
            await message.channel.send(str_addmessage)

    #Other commands
    if cmd in standalone_wordlist_all:
        authbool, user_gbsfmid, user_apikey, user_shortuid, user_longuid = await run_db(gbsfm.gbsfm_isauthed, message.author.id)
        if authbool == 0:
            await message.channel.send(string_not_authed_response)
            return
        #Stoat-stats
        if cmd in wordlist_stoat_list:
            await message.author.send(await run_db(gbsfm.gbsfm_stoats, user_gbsfmid))
        #Fav current song
        if cmd in wordlist_faves:
            await message.channel.send(await run_db(gbsfm.gbsfm_addfav, user_gbsfmid, user_longuid))
        #Add/remove/list role(s)
        if cmd in wordlist_roles:
            if cmd == '!listroles':
                await message.author.send(string_available_roles)
                return
            role_name = args.split()[0] if args else ''
            role = 0
            if role_name == "he_him":
                role = 805517499063468094
            if role_name == "she_her":
                role = 805517609310355456
            if role_name == "they_them":
                role = 805517633658945576
            if role_name == "sickos":
                role = 805749035037622322
            if role != 0:
                role = discord.utils.get(message.guild.roles, id=role)
                if cmd == '!addrole':
                    await message.author.add_roles(role)
                    await message.author.send(string_role_added)
                if cmd == '!removerole':
                    await message.author.remove_roles(role)
                    await message.author.send(string_role_removed)
            else:
                await message.author.send(string_unknown_role)
        #Give tokens
        if cmd in wordlist_tokens:
            if cmd == '!givetokens':
                valid_group = 0
                for role in message.author.roles:
                    if str(role.id) in list_roles_give_tokens: #Needed role to give tokens
                        valid_group = 1
                        token_message = message.content.split()
                        if len(token_message) == 3:
                            token_recipient = token_message[1][2:len(token_message[1])-1]
                            if token_recipient[:1] == "!":
                                token_recipient = token_recipient[1:len(token_recipient)]
                            token_recipient_short = str(message.mentions[0])
                            token_amount = token_message[2]
                            print(token_recipient)
                            token_response = await run_db(gbsfm.gbsfm_givetokens, token_recipient, token_recipient_short, token_amount)
                            await message.channel.send(token_response)
                        else:
                            print(token_message)
                if valid_group == 0:
                    await message.channel.send(token_response_no_allowed)
            #Check tokens
            else:
                user_longuid = "<@" + user_longuid + ">"
                token_response = await run_db(gbsfm.gbsfm_gettokens, user_gbsfmid, user_longuid)
                await message.channel.send(token_response)
        #Play jingle
        if cmd in wordlist_jingle:
            valid_group = 0
            for role in message.author.roles:
                    if str(role.id) in list_roles_play_jingle: #Needed role to play jingle
                        valid_group = 1
                        user_longuid = "<@" + str(user_longuid) + ">"
                        add_success, str_addmessage, added_songid = await run_db(gbsfm.gbsfm_jingle, user_longuid)
                        if add_success == 1:
                            msgid = await message.channel.send(str_addmessage)
                            await run_db(gbsfm.gbsfm_add_botmessage, msgid.id, added_songid)
                        if add_success == 0:
                            msgid = await message.channel.send(str_addmessage)
            if valid_group == 0:
                await message.channel.send(string_jingle_deny)
        #Check when your next dong is playing
        if cmd in wordlist_when:
            result, reponsemessage = await run_db(gbsfm.gbsfm_when, user_gbsfmid)
            await message.channel.send(reponsemessage)
        #Wolfram Alpha
        if cmd in wordlist_wa:
            if not args:
                await message.channel.send("Usage: @wa <question>")
            else:
                await message.channel.send(await run_db(wa.wa_query, args))
        #Voting
        if cmd in wordlist_vote_list:
            votesuccess, returnmessage = await run_db(gbsfm.gbsfm_vote, args.split(), user_gbsfmid, user_apikey)
            await message.channel.send(returnmessage)
        #Stream password stuff
        if cmd in wordlist_stream:
            valid_group = 0
            for role in message.author.roles:
                    if str(role.id) in list_roles_system: #Needed role to restart shit
                        valid_group = 1
            if valid_group == 1:
                if cmd == '!newstreampw':
                    streampw = await run_db(gbsfm.gbsfm_streampw, 'set')
                if cmd == '!getstreampw':
                    streampw = await run_db(gbsfm.gbsfm_streampw, 'get')
                await message.author.send(streampw)
            else:
                await message.channel.send(string_streampw_denied)
        #Hit or shit
        if cmd in wordlist_hitorshit:
            user_longuid = "<@" + str(user_longuid) + ">"
            if cmd == '!hit':
                #print('fart')
                add_success, str_addmessage, added_songid = await run_db(gbsfm.gbsfm_play, 'highrating', user_gbsfmid, user_apikey, user_longuid, 4.8)
            elif cmd == '!shit':
                add_success, str_addmessage, added_songid = await run_db(gbsfm.gbsfm_play, 'lowrating', user_gbsfmid, user_apikey, user_longuid, 2)
            if add_success == 1:
                msgid = await message.channel.send(str_addmessage)
                await run_db(gbsfm.gbsfm_add_botmessage, msgid.id, added_songid)
            if add_success == 0:
                msgid = await message.channel.send(str_addmessage)
        #Youtube download
        if cmd in wordlist_youtubedl:
            if not args:
                await message.channel.send("Usage: !ytdl <link> (max " + str(gbsfm.YTDL_MAX_DURATION // 60) + " minutes)")
            elif ytdl_lock.locked():
                await message.channel.send("I'm already downloading something, try again in a bit.")
            else:
                async with ytdl_lock:
                    youtubelink = args.split()[0]
                    print(youtubelink)
                    dl_success, msg = await run_db(gbsfm.gbsfm_ytdlsong, user_gbsfmid, user_apikey, youtubelink)
                await message.channel.send(msg)
        #Undo last added dong
        if cmd in wordlist_undo:
            if user_gbsfmid == '73':
                msg = 'Yeah, no...'
            else:
                user_longuid = "<@" + str(user_longuid) + ">"
                msg = await run_db(gbsfm.gbsfm_undo, user_gbsfmid, user_longuid)
            await message.channel.send(msg)

    if cmd == '!idcheck':
        valid_group = 0
        for role in message.author.roles:
            if str(role.id) in list_roles_system: #Needed role to restart shit
                valid_group = 1
        if valid_group == 1:
            content = message.content.split(' ')
            #user = await client.fetch_user(int(content))
            #print(user)
            print(content[1][3:30])
        else:
            await message.channel.send('Denied')

#Stuff you can do un-authed

    #Playing?
    if "playing?" in message.content.lower():
        artwork, textreply, songid = await run_db(playing.playingquestion)
        msgid = await message.channel.send(artwork)
        await run_db(gbsfm.gbsfm_add_botmessage, msgid.id, songid)
        msgid = await message.channel.send(textreply)
        await run_db(gbsfm.gbsfm_add_botmessage, msgid.id, songid)

    #Authing
    if cmd == '!auth':
        newmessage = message.content.split()
        #Remove the message so the API key doesn't stay visible in the channel
        #(not possible in DMs, where only the user can see it anyway)
        if message.guild is not None:
            try:
                await message.delete()
            except discord.HTTPException as e:
                print(f"Could not delete !auth message: {e}")
        if len(newmessage) < 2:
            await message.channel.send("Usage: !auth <your gbs.fm API key>")
            return
        authid = newmessage[1]
        auth_success, auth_message = await run_db(gbsfm.gbsfm_auth, authid, str(message.author), str(message.author.id))
        await message.channel.send(auth_message)

#Vote by reacting 1-5 on the dong
@client.event
async def on_raw_reaction_add(reaction):
    vote_emoji = hashlib.md5(reaction.emoji.name.encode("utf-8")).hexdigest()
    voteresult, votestring = await run_db(gbsfm.gbsfm_reactionvote, vote_emoji, str(reaction.message_id), reaction.user_id)
    print(voteresult)
    if not (voteresult == 'unvoteable' or voteresult == 'unused_emoji'):
        channel = client.get_channel(reaction.channel_id)
        await channel.send(votestring)

 #This updates the "game" the bot is playing with the current song
#client.loop.create_task(update_playing())

client.run(config.discord_bot_token)
