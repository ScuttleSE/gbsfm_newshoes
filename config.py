#!/usr/bin/env python
#
# Bot configuration. Every value is read from an environment variable, with a
# default for local testing. Put real values in a .env file (see .env.example);
# docker compose loads it automatically. Never commit secrets to this file.

import os


def _env(name, default=''):
    return os.environ.get(name, default)


def _env_list(name, default=''):
    #Comma-separated list, e.g. "123,456"
    return [item.strip() for item in os.environ.get(name, default).split(',') if item.strip()]


#Discord bot settings
discord_application_id = _env('DISCORD_APPLICATION_ID')
discord_bot_token = _env('DISCORD_BOT_TOKEN')
discord_ignored_ids = _env_list('DISCORD_IGNORED_IDS') #Long discord IDs of users the bot should ignore
discord_ignored_channel_ids = _env_list('DISCORD_IGNORED_CHANNEL_IDS') #Discord IDs of channels the bot should ignore messages from (gbs-fm)

#Database settings
mysql_dbhost = _env('MYSQL_HOST', 'localhost')
mysql_user = _env('MYSQL_USER', 'gbsfm')
mysql_passwd = _env('MYSQL_PASSWORD')
mysql_db = _env('MYSQL_DATABASE', 'gbsfm')

#Various gbs.fm settings
gbsfm_baseurl = _env('GBSFM_BASEURL', 'https://gbs.fm')

#The bot's own gbs.fm account, used to add jingles
shoes_id = _env('SHOES_ID')
shoes_apikey = _env('SHOES_APIKEY')

#Wolfram alpha token
wa_token = _env('WA_TOKEN')

#Base URL of the service that runs the !restart* scripts
controller_url = _env('CONTROLLER_URL', 'http://controller')

#Optional cookies file for yt-dlp (used if it exists)
ytdl_cookiefile = _env('YTDL_COOKIEFILE', '/data/cookies.txt')
