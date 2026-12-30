# gateway-model-names

Finds LLM Gateway model names in AssemblyAI's docs, SDKs, skill, MCP and starter code that are gone or about to be retired. It compares them with `GET /v1/models`, which needs no key, so it can run in CI without a secret. This is an unofficial script.

```bash
curl -s https://www.assemblyai.com/docs/llms-full.txt -o llms-full.txt
git clone --depth 1 https://github.com/AssemblyAI/assemblyai-skill
python3 check_model_names.py assemblyai-skill llms-full.txt
```

It exits with 1 if a name is gone, or if there is nothing to read. A name with a `retirement_date` is only a warning. It does not check speech model names.

## Updating the files

```bash
python3 check_model_names.py --write gpt-5.6-luna --within 30 assemblyai-skill assemblyai-python-sdk
```

`--write` takes the model you want named instead. In code the old name is replaced. In a table the old row or entry is removed. `--within 30` also covers names that retire in the next 30 days. The replacement has to be on the live list with no retirement date, otherwise nothing changes.

Sentences that mention a model aren't rewritten, so read the diff before you merge it. If a fallback may now be the same model as the one it backs up, the script prints `CHECK` with the line.

On December 30, 2026 this command, run on the skill, the Python SDK and the two reference voice agents, edited 7 files and left no name that is gone. The skill's own `pytest -m codeblocks` still passed. `gpt-5.6-luna` is only an example. The account used here has no access to it, so the edited examples weren't sent to the Gateway.

## Result on December 30, 2026

Read: the docs (`llms-full.txt`), the skill, the MCP server, both SDKs, the CLI, Blurt, and the voice agent starters and reference agents. The MCP server, the Node SDK, the CLI and the starters had nothing to report.

```
GONE gpt-4o
  assemblyai-python-sdk/assemblyai/llm_gateway/v1/client.py:119
  assemblyai-python-sdk/assemblyai/llm_gateway/v1/async_client.py:134
GONE gpt-5
  assemblyai-skill/skills/assemblyai/references/llm-gateway.md:55
  assemblyai-pipecat-reference-voice-agent/skills/llm-model/SKILL.md:41
  assemblyai-livekit-reference-voice-agent/skills/llm-model/SKILL.md:41
  llms-full.txt:67267
GONE gpt-5-mini
  assemblyai-skill/skills/assemblyai/references/llm-gateway.md:57
  assemblyai-skill/skills/assemblyai/references/llm-gateway.md:448
  assemblyai-skill/skills/assemblyai/references/llm-gateway.md:502
  assemblyai-python-sdk/README.md:1760
  assemblyai-python-sdk/CLAUDE.md:541
  assemblyai-python-sdk/CLAUDE.md:548
  assemblyai-pipecat-reference-voice-agent/skills/llm-model/SKILL.md:41
  assemblyai-livekit-reference-voice-agent/skills/llm-model/SKILL.md:41
  llms-full.txt:67268
GONE gpt-5-nano
  assemblyai-skill/skills/assemblyai/references/llm-gateway.md:56
  assemblyai-pipecat-reference-voice-agent/skills/llm-model/SKILL.md:41
  assemblyai-livekit-reference-voice-agent/skills/llm-model/SKILL.md:41
GONE kimi-k2.5
  assemblyai-skill/skills/assemblyai/references/llm-gateway.md:550
RETIRES 2027-01-22 claude-opus-4-5-20251101
  assemblyai-skill/skills/assemblyai/references/llm-gateway.md:37
  assemblyai-pipecat-reference-voice-agent/skills/llm-model/SKILL.md:39
  assemblyai-livekit-reference-voice-agent/skills/llm-model/SKILL.md:39
RETIRES 2027-05-07 gemini-3.1-flash-lite
  assemblyai-pipecat-reference-voice-agent/skills/llm-model/SKILL.md:40
  assemblyai-livekit-reference-voice-agent/skills/llm-model/SKILL.md:40
  llms-full.txt:67280
RETIRES 2027-01-14 gpt-4.1
  assemblyai-skill/skills/assemblyai/references/llm-gateway.md:58
  assemblyai-pipecat-reference-voice-agent/skills/llm-model/SKILL.md:41
  assemblyai-livekit-reference-voice-agent/skills/llm-model/SKILL.md:41
  llms-full.txt:66883
  llms-full.txt:66917
  llms-full.txt:67266
  llms-full.txt:68422
726 files read, 19 places with a name that is gone, 13 with one that is being retired
```
