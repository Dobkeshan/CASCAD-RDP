package main

import (
    "context"
    "crypto/tls"
    "flag"
    "log"
    "math/rand"
    "net/http"
    "os"
    "os/signal"
    "strings"
    "syscall"
    "time"

    "github.com/gorilla/websocket"
)

type config struct {
    serverURL       string
    authToken       string
    minBackoff      time.Duration
    maxBackoff      time.Duration
    caBundlePath    string
    insecureSkipTLS bool
}

func loadConfig() config {
    var cfg config

    defaultURL := getenv("AGENT_URL", "wss://localhost:8443/ws")
    defaultAuth := getenv("AGENT_AUTH", "")
    defaultMin := getenvDuration("AGENT_MIN_BACKOFF", 1*time.Second)
    defaultMax := getenvDuration("AGENT_MAX_BACKOFF", 30*time.Second)
    defaultCABundle := getenv("AGENT_CA_BUNDLE", "")
    defaultInsecure := getenvBool("AGENT_INSECURE_SKIP_TLS_VERIFY", false)

    flag.StringVar(&cfg.serverURL, "url", defaultURL, "WebSocket URL, e.g. wss://example.com/ws")
    flag.StringVar(&cfg.authToken, "auth", defaultAuth, "Bearer token for Authorization header")
    flag.DurationVar(&cfg.minBackoff, "min-backoff", defaultMin, "Minimum reconnect backoff")
    flag.DurationVar(&cfg.maxBackoff, "max-backoff", defaultMax, "Maximum reconnect backoff")
    flag.StringVar(&cfg.caBundlePath, "ca-bundle", defaultCABundle, "Optional path to CA bundle (PEM)")
    flag.BoolVar(&cfg.insecureSkipTLS, "insecure-skip-tls-verify", defaultInsecure, "Skip TLS certificate verification (NOT recommended)")
    flag.Parse()

    if cfg.minBackoff <= 0 {
        cfg.minBackoff = 1 * time.Second
    }
    if cfg.maxBackoff < cfg.minBackoff {
        cfg.maxBackoff = 30 * time.Second
    }
    return cfg
}

func main() {
    cfg := loadConfig()
    ctx, cancel := signal.NotifyContext(context.Background(), syscall.SIGINT, syscall.SIGTERM)
    defer cancel()

    if err := run(ctx, cfg); err != nil {
        log.Fatalf("agent exited with error: %v", err)
    }
}

func run(ctx context.Context, cfg config) error {
    tlsConfig := &tls.Config{MinVersion: tls.VersionTLS12}
    if cfg.insecureSkipTLS {
        tlsConfig.InsecureSkipVerify = true // intended only for testing
    }
    if cfg.caBundlePath != "" {
        // Let the standard TLS config load system pool; users can provide custom CA via env var SSL_CERT_FILE
        os.Setenv("SSL_CERT_FILE", cfg.caBundlePath)
    }

    dialer := websocket.Dialer{
        Proxy:            http.ProxyFromEnvironment,
        HandshakeTimeout: 20 * time.Second,
        TLSClientConfig:  tlsConfig,
        EnableCompression: true,
    }

    headers := http.Header{}
    if strings.TrimSpace(cfg.authToken) != "" {
        headers.Set("Authorization", "Bearer "+cfg.authToken)
    }

    minB := cfg.minBackoff
    maxB := cfg.maxBackoff

    for {
        select {
        case <-ctx.Done():
            return nil
        default:
        }

        c, _, err := dialer.DialContext(ctx, cfg.serverURL, headers)
        if err != nil {
            sleep := jitterBackoff(minB, maxB)
            time.Sleep(sleep)
            continue
        }

        // Successful connection; reset backoff
        minB = cfg.minBackoff

        // Reader loop
        readDone := make(chan struct{})
        go func() {
            defer close(readDone)
            for {
                _, message, err := c.ReadMessage()
                if err != nil {
                    return
                }
                // Placeholder: handle incoming messages
                _ = message
            }
        }()

        // Periodic ping to keep connection alive
        pingTicker := time.NewTicker(20 * time.Second)
        defer pingTicker.Stop()

        loop:
        for {
            select {
            case <-ctx.Done():
                _ = c.WriteControl(websocket.CloseMessage, websocket.FormatCloseMessage(websocket.CloseNormalClosure, ""), time.Now().Add(3*time.Second))
                c.Close()
                return nil
            case <-readDone:
                c.Close()
                break loop
            case <-pingTicker.C:
                _ = c.WriteControl(websocket.PingMessage, nil, time.Now().Add(5*time.Second))
            }
        }

        // Exponential backoff on disconnect
        minB = nextBackoff(minB, cfg.maxBackoff)
    }
}

func getenv(key, fallback string) string {
    v := os.Getenv(key)
    if v == "" {
        return fallback
    }
    return v
}

func getenvDuration(key string, fallback time.Duration) time.Duration {
    v := os.Getenv(key)
    if v == "" {
        return fallback
    }
    d, err := time.ParseDuration(v)
    if err != nil {
        return fallback
    }
    return d
}

func getenvBool(key string, fallback bool) bool {
    v := os.Getenv(key)
    if v == "" {
        return fallback
    }
    switch strings.ToLower(strings.TrimSpace(v)) {
    case "1", "true", "yes", "y":
        return true
    case "0", "false", "no", "n":
        return false
    default:
        return fallback
    }
}

func jitterBackoff(current, max time.Duration) time.Duration {
    // Clamp current to max
    if current > max {
        current = max
    }
    // Add up to 20% jitter
    jitter := time.Duration(rand.Int63n(int64(current) / 5))
    return current + jitter
}

func nextBackoff(current, max time.Duration) time.Duration {
    next := current * 2
    if next > max {
        next = max
    }
    return next
}

