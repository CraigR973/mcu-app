#!/bin/bash
exec "${BASH_SOURCE[0]%/*}/../scripts/with-node.sh" pnpm --filter @mcu/web dev
