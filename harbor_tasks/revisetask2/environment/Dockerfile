# Terminal-Bench Canary String, DO NOT REMOVE:

    FROM python:3.13-slim-bookworm

    # Install procps for ps diagnostics
    RUN apt-get update && apt-get install -y procps && rm -rf /var/lib/apt/lists/*
    
    # Fix bash "Inappropriate ioctl" noise by removing -i flag from parent calls
    RUN mv /bin/bash /bin/bash.real && \
        echo '#!/bin/sh\nnew_args=""\nfor arg in "$@"; do \n  case "$arg" in \n    -i) continue ;; \n    -ic) new_args="$new_args -c" ;; \n    -ci) new_args="$new_args -c" ;; \n    *) new_args="$new_args \"$arg\"" ;; \n  esac \ndone\neval "exec /bin/bash.real $new_args"' > /bin/bash && \
        chmod +x /bin/bash
    
    WORKDIR /app
    
    # Only copy application files into the image (never tests/ or solution/).
    COPY app/ /app/
    
    # Run as non-root to avoid privileged assumptions. Use 1000 as it's common.
    RUN useradd -m -u 1000 ciuser \
        && chown -R ciuser:ciuser /app \
        && chmod -R 755 /app \
        && mkdir -p /logs/agent /logs/verifier \
        && chown -R ciuser:ciuser /logs \
        && chmod -R 0777 /logs \
        && chmod -R g+s /logs
    
    USER ciuser