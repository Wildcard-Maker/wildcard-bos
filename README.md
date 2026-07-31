# Wildcard Maker BOS

Wildcard Maker 的开放式个人业务操作系统（Business Operating System）项目。

本仓库逐步开放经过真实作业检验的 Agent Skills、Playbooks、模板、方法文档和示例，帮助个人把 AI 从临时对话工具转变为可持续运行的协作系统。

An open-source Business Operating System by Wildcard Maker, built from field-tested Agent Skills, playbooks, templates, methods, and examples.

## Current Release

首个公开模块是 `task-brief-builder`。其他模块只在完成真实作业验证、通用化和隐私检查后加入，不为展示完整度而预先搭建空目录。

### Skills

### task-brief-builder

把已经讨论到一定程度的事项编译成一份可执行的任务书，支持：

- 当前窗口先复述、对齐，再继续执行；
- 将任务交给另一个窗口或 Agent；
- 为中断、重连或跨设备续作补足最小充分上下文；
- 明确交付物、完成标准、执行边界、请示条件和状态回写要求。

它不替代项目总控、任务状态文件或讨论综述，而是在“讨论”与“执行”之间建立一份清晰的执行契约。

## Installation

在支持 Agent Skills 的环境中，安装：

```text
https://github.com/Wildcard-Maker/wildcard-bos/tree/main/skills/task-brief-builder
```

在 Codex 中也可以让 `skill-installer` 从上述 GitHub 路径安装。

## Typical Triggers

- “把刚才讨论的内容整理成执行任务书。”
- “先复述并对齐这个任务，再开始执行。”
- “我要把任务交给另一个窗口，补齐它需要的上下文。”
- “这个窗口要中断了，生成一份新 Agent 可以直接接手的任务说明。”

## Design Principles

- 最小充分上下文，而不是复制全部聊天记录；
- 明确区分已确认要求、可核验事实、Agent 推断和未决问题；
- 把交付物与完成标准写清，把实现细节留给执行 Agent 判断；
- 不为了使用任务书而机械切换窗口或拆分 Agent；
- 只在任务生命周期确有需要时要求状态回写。

## Status

Wildcard Maker BOS 当前处于 `v0.x` 实践迭代阶段。仓库内容可能根据真实使用反馈继续调整。

## License

MIT License
