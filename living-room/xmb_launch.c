#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <unistd.h>

#define RETRO_API_VERSION 1
#define RETRO_ENVIRONMENT_SHUTDOWN 7

struct retro_game_geometry {
   unsigned base_width;
   unsigned base_height;
   unsigned max_width;
   unsigned max_height;
   float aspect_ratio;
};

struct retro_system_timing {
   double fps;
   double sample_rate;
};

struct retro_system_av_info {
   struct retro_game_geometry geometry;
   struct retro_system_timing timing;
};

struct retro_system_info {
   const char *library_name;
   const char *library_version;
   const char *valid_extensions;
   bool need_fullpath;
   bool block_extract;
};

struct retro_game_info {
   const char *path;
   const void *data;
   size_t size;
   const char *meta;
};

typedef bool (*retro_environment_t)(unsigned cmd, void *data);

static retro_environment_t environ_cb;
static int shutdown_pending;

void retro_set_environment(retro_environment_t cb) { environ_cb = cb; }
void retro_set_video_refresh(void *cb) { (void)cb; }
void retro_set_audio_sample(void *cb) { (void)cb; }
void retro_set_audio_sample_batch(void *cb) { (void)cb; }
void retro_set_input_poll(void *cb) { (void)cb; }
void retro_set_input_state(void *cb) { (void)cb; }
void retro_init(void) {}
void retro_deinit(void) {}
unsigned retro_api_version(void) { return RETRO_API_VERSION; }

void retro_get_system_info(struct retro_system_info *info)
{
   info->library_name = "XMB Launch";
   info->library_version = "1";
   info->valid_extensions = "launch";
   info->need_fullpath = true;
   info->block_extract = false;
}

void retro_get_system_av_info(struct retro_system_av_info *info)
{
   info->geometry.base_width = 320;
   info->geometry.base_height = 240;
   info->geometry.max_width = 320;
   info->geometry.max_height = 240;
   info->geometry.aspect_ratio = 4.0f / 3.0f;
   info->timing.fps = 60.0;
   info->timing.sample_rate = 48000.0;
}

void retro_set_controller_port_device(unsigned port, unsigned device)
{
   (void)port;
   (void)device;
}

void retro_reset(void) {}

static void request_shutdown(void)
{
   shutdown_pending = 1;
   if (environ_cb)
      environ_cb(RETRO_ENVIRONMENT_SHUTDOWN, NULL);
}

void retro_run(void)
{
   if (shutdown_pending)
      request_shutdown();
}

size_t retro_serialize_size(void) { return 0; }
bool retro_serialize(void *data, size_t size) { (void)data; (void)size; return false; }
bool retro_unserialize(const void *data, size_t size) { (void)data; (void)size; return false; }
void retro_cheat_reset(void) {}
void retro_cheat_set(unsigned index, bool enabled, const char *code)
{
   (void)index;
   (void)enabled;
   (void)code;
}

static bool write_next(const char *cmd)
{
   const char *home = getenv("HOME");
   char path[512];
   FILE *f;
   if (!home || !home[0])
      return false;
   snprintf(path, sizeof path, "%s/.xmb-next", home);
   f = fopen(path, "w");
   if (!f)
      return false;
   if (fputs(cmd, f) < 0)
   {
      fclose(f);
      return false;
   }
   if (cmd[0] && cmd[strlen(cmd) - 1] != '\n')
      fputc('\n', f);
   fclose(f);
   return true;
}

bool retro_load_game(const struct retro_game_info *info)
{
   char buf[4096];
   FILE *f;
   size_t n;
   if (!info || !info->path || !info->path[0])
      return false;
   f = fopen(info->path, "r");
   if (!f)
      return false;
   n = fread(buf, 1, sizeof buf - 1, f);
   fclose(f);
   buf[n] = 0;
   while (n && (buf[n - 1] == '\n' || buf[n - 1] == '\r' || buf[n - 1] == ' '))
      buf[--n] = 0;
   if (!n || !write_next(buf))
      return false;
   {
      FILE *logf = fopen("/tmp/xmb-launch.log", "a");
      if (logf)
      {
         fprintf(logf, "launch %s\n", buf);
         fclose(logf);
      }
   }
   fflush(NULL);
   _exit(0);
   return true;
}

bool retro_load_game_special(unsigned type, const struct retro_game_info *info, size_t num)
{
   (void)type;
   (void)info;
   (void)num;
   return false;
}

void retro_unload_game(void) {}
unsigned retro_get_region(void) { return 0; }
void *retro_get_memory_data(unsigned id) { (void)id; return NULL; }
size_t retro_get_memory_size(unsigned id) { (void)id; return 0; }
