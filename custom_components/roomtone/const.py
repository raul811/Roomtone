"""Constants for Roomtone."""
DOMAIN = "roomtone"

# Common
CONF_ID = "id"
CONF_NAME = "name"
CONF_ENTITIES = "entities"
CONF_ENABLED = "enabled"

# Schedules
CONF_SCHEDULES = "schedules"
CONF_TIME = "time"
CONF_DAYS = "days"
CONF_VOLUME = "volume"
CONF_FADE = "fade"
CONF_ACTION = "action"
CONF_MEDIA_ID = "media_id"  # legacy single value
CONF_MEDIA_IDS = "media_ids"
CONF_RANDOM = "random_pick"
CONF_MEDIA_TYPE = "media_type"
CONF_ENQUEUE = "enqueue"
CONF_RADIO_MODE = "radio_mode"
CONF_SHUFFLE = "shuffle"
CONF_SKIP_PLAYING = "skip_if_playing"
CONF_STOP_AFTER = "stop_after"
CONF_SET_VOLUME = "set_volume_on_play"

# Quiet hours / volume caps
CONF_CAPS = "caps"
CONF_START = "start"
CONF_END = "end"
CONF_MAX_VOLUME = "max_volume"

# Night mode
CONF_NIGHT = "night"
CONF_RESTORE = "restore"

DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]  # matches datetime.weekday()

ACTION_VOLUME = "volume"
ACTION_PLAY = "play"
ACTION_STOP = "stop"
ACTION_ALARM = "alarm"
ACTIONS = [ACTION_VOLUME, ACTION_PLAY, ACTION_ALARM, ACTION_STOP]
MEDIA_TYPES = ["auto", "playlist", "radio", "album", "track", "artist"]
ENQUEUE_MODES = ["replace", "play", "next", "replace_next", "add"]

SERVICE_SET_VOLUME = "set_volume"
SERVICE_RUN_SCHEDULE = "run_schedule"
SERVICE_NIGHT_MODE = "set_night_mode"

TYPE_SCHEDULE = "schedule"
TYPE_CAP = "cap"
TYPE_NIGHT = "night"

NIGHT_DEFAULTS = {CONF_VOLUME: 20, CONF_ENTITIES: [], CONF_RESTORE: True}

CONF_DAYS_PRESET = "days_preset"
DAY_PRESETS = {
    "every_day": DAYS,
    "weekdays": DAYS[:5],
    "weekend": DAYS[5:],
}
DAYS_PRESET_OPTIONS = ["every_day", "weekdays", "weekend", "custom"]

ACTION_PREFIX = {ACTION_VOLUME: "Volume", ACTION_PLAY: "Media", ACTION_ALARM: "Alarm", ACTION_STOP: "Stop"}

CONF_FADE_IN = "fade_in"        # seconds to ramp up to the target volume (0 = off)
CONF_FADE_START = "fade_start"  # starting volume in percent for the ramp
CONF_SNOOZE = "snooze_minutes"

SERVICE_SNOOZE = "snooze_alarm"
SERVICE_DISMISS = "dismiss_alarm"
