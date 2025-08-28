SHELL := /usr/bin/bash

APP := agent
BIN_DIR := bin
GO := go

.PHONY: all build clean tidy linux darwin windows

all: tidy build

tidy:
	$(GO) mod tidy

build: linux darwin windows

linux:
	GOOS=linux GOARCH=amd64 $(GO) build -o $(BIN_DIR)/$(APP) ./cmd/agent

darwin:
	GOOS=darwin GOARCH=amd64 $(GO) build -o $(BIN_DIR)/$(APP) ./cmd/agent

windows:
	GOOS=windows GOARCH=amd64 $(GO) build -o $(BIN_DIR)/$(APP).exe ./cmd/agent

clean:
	rm -rf $(BIN_DIR)

