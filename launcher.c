#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

static int run_open(const char *url) {
    pid_t child = fork();
    if (child == 0) {
        execl("/usr/bin/open", "open", url, (char *)NULL);
        _exit(127);
    }
    return child > 0 ? 0 : -1;
}

static int is_available(const char *url) {
    pid_t child = fork();
    if (child == 0) {
        execl("/usr/bin/curl", "curl", "-fsS", "--max-time", "1", url, (char *)NULL);
        _exit(127);
    }
    if (child < 0) {
        return 0;
    }

    int status = 0;
    if (waitpid(child, &status, 0) < 0) {
        return 0;
    }
    return WIFEXITED(status) && WEXITSTATUS(status) == 0;
}

static int start_server(
    const char *project_dir,
    const char *runtime_path,
    const char *data_dir,
    const char *app_host,
    const char *app_port,
    const char *app_url,
    const char *allowed_hosts,
    const char *allowed_origins
) {
    if (access(runtime_path, X_OK) != 0) {
        fprintf(stderr, "Executavel nao encontrado: %s\n", runtime_path);
        return -1;
    }

    if (mkdir(data_dir, 0700) != 0 && errno != EEXIST) {
        fprintf(stderr, "Nao foi possivel criar o diretorio de dados: %s\n", data_dir);
        return -1;
    }

    char log_path[PATH_MAX];
    if (snprintf(log_path, sizeof(log_path), "%s/server.log", data_dir) >= (int)sizeof(log_path)) {
        return -1;
    }

    pid_t child = fork();
    if (child == 0) {
        int log_fd = open(log_path, O_WRONLY | O_CREAT | O_APPEND, 0600);
        if (log_fd < 0 || setsid() < 0 || chdir(project_dir) != 0) {
            _exit(126);
        }

        int null_fd = open("/dev/null", O_RDONLY);
        if (null_fd >= 0) {
            dup2(null_fd, STDIN_FILENO);
            close(null_fd);
        }
        dup2(log_fd, STDOUT_FILENO);
        dup2(log_fd, STDERR_FILENO);
        close(log_fd);

        setenv("APP_HOST", app_host, 1);
        setenv("APP_PORT", app_port, 1);
        setenv("APP_URL", app_url, 1);
        setenv("APP_ALLOWED_HOSTS", allowed_hosts, 1);
        setenv("APP_ALLOWED_ORIGINS", allowed_origins, 1);
        setenv("SISTEMA_FINANCEIRO_DATA_DIR", data_dir, 1);
        execl(runtime_path, runtime_path, (char *)NULL);
        _exit(127);
    }

    return child > 0 ? 0 : -1;
}

int main(void) {
    const char *home = getenv("HOME");
    const char *app_host = getenv("APP_HOST");
    const char *app_port = getenv("APP_PORT");
    const char *configured_url = getenv("APP_URL");
    const char *allowed_hosts = getenv("APP_ALLOWED_HOSTS");
    const char *allowed_origins = getenv("APP_ALLOWED_ORIGINS");

    if (!home || !*home) {
        fprintf(stderr, "A variavel HOME nao esta definida.\n");
        return 1;
    }

    app_host = app_host && *app_host ? app_host : "127.0.0.1";
    app_port = app_port && *app_port ? app_port : "8010";
    allowed_hosts = allowed_hosts ? allowed_hosts : "";
    allowed_origins = allowed_origins ? allowed_origins : "";

    char project_dir[PATH_MAX];
    char runtime_path[PATH_MAX];
    char data_dir[PATH_MAX];
    char app_url[PATH_MAX];

    if (snprintf(project_dir, sizeof(project_dir), "%s/Documents/Sistema Financeiro", home) >= (int)sizeof(project_dir) ||
        snprintf(runtime_path, sizeof(runtime_path), "%s/SistemaFinanceiro/SistemaFinanceiro", project_dir) >= (int)sizeof(runtime_path) ||
        snprintf(data_dir, sizeof(data_dir), "%s/data", project_dir) >= (int)sizeof(data_dir)) {
        fprintf(stderr, "O caminho de instalacao excede o limite suportado.\n");
        return 1;
    }

    if (configured_url && *configured_url) {
        if (snprintf(app_url, sizeof(app_url), "%s", configured_url) >= (int)sizeof(app_url)) {
            return 1;
        }
    } else if (snprintf(app_url, sizeof(app_url), "http://sistema-financeiro.localhost:%s", app_port) >= (int)sizeof(app_url)) {
        return 1;
    }

    if (!is_available(app_url) && start_server(
        project_dir,
        runtime_path,
        data_dir,
        app_host,
        app_port,
        app_url,
        allowed_hosts,
        allowed_origins
    ) != 0) {
        return 1;
    }

    for (int attempt = 0; attempt < 40 && !is_available(app_url); attempt++) {
        usleep(250000);
    }

    run_open(app_url);
    return 0;
}
