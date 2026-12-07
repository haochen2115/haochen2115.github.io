# Settling In

**Does a home robot get better the longer it lives in a home?**

**Read the report:** https://haochen2115.github.io/embodied-notes/settling-in/ ([English](https://haochen2115.github.io/embodied-notes/settling-in/en/) · [中文](https://haochen2115.github.io/embodied-notes/settling-in/zh/))

![A whole house from above, a single-arm home robot at a table, and what its cameras and detector see](assets/figs/en/scene.png)

A home robot driven by a language model (Claude Opus 5.5) lived in a simulated home for 30 days, doing four chores a day, with no training: all it carried from one day to the next were the notes and code it wrote for itself. Partway through, the family quietly reorganized, a joint in its arm slipped, and finally the household moved house. A copy of the robot whose memory was wiped every morning did exactly the same chores, so every chore can be compared one to one.

Main results (4 homes):

- It gets better with time: from 42% of chores on days 1–3 to 92% on days 7–9; the memoryless copy scored 38% and 25%. Over 30 days, 81% vs. 28%, at less than half the LLM cost.
- What it learns is the home, not dexterity: putting things back where they belong, 77% vs. 12%.
- Changes cause a dip, then recovery: each item the family moved caused exactly one mistake; when the joint slipped, the robot diagnosed its own calibration and was back at 94% the next day.
- Experience survives a move: 85% in the first 3 days in a new house, against 39% for a robot starting from scratch in the same house.

This repository hosts the report only; the experiment code is not released.

## 简介

**家用机器人能不能在一个家里住得越久、做得越好？**

**阅读报告：** https://haochen2115.github.io/embodied-notes/settling-in/zh/

一个由大模型（Claude Opus 5.5）驱动的家用机器人在仿真的家里住了 30 天，每天做 4 件家务，不训练任何参数，只靠自己写下的笔记和代码。中途家人悄悄重新收纳、它的关节打滑，最后整家搬走。一个每天清空记忆的"自己"做完全相同的家务作为对照。4 个家里，有记忆的机器人 30 天完成 81% 的家务，对照只有 28%；搬进新房子的头 3 天就有 85%，同一套房子里从零开始的只有 39%。

本仓库只包含报告页面，实验代码未公开。

---

Hao Chen · haochen2115@gmail.com
