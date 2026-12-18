<template>
  <view class="page prompt-page">
    <view class="hero">
      <view class="hero-title">随机配对提示词</view>
      <view class="hero-sub">场景空镜 × 人物六视图 · 文生图专用提示词</view>
    </view>

    <view class="card">
      <view class="card-title">主题配对</view>
      <view class="small muted">从场景库随机选一个空间，从人物库随机选一个角色，再把人物放进场景，生成可直接给 AI 工具的文生图提示词。</view>
      <view class="btn primary block mt16" :class="{ disabled: busy }" @tap="generate()">{{ busy ? '生成中…' : '随机配对生成' }}</view>
      <view class="row wrap gap8 mt16">
        <view class="btn ghost sm" @tap="openGroups">管理模板组</view>
        <text class="small muted" style="align-self: center">可添加自己的场景 / 人物提示词组</text>
      </view>
      <view class="row wrap gap8 mt16" v-if="data">
        <view class="btn plain sm" :class="{ disabled: busy }" @tap="swapScene">只换场景</view>
        <view class="btn plain sm" :class="{ disabled: busy }" @tap="swapCharacter">只换人物</view>
        <view class="btn ghost sm" :class="{ disabled: busy }" @tap="copyAll">复制全部提示词</view>
      </view>
      <view v-if="data" class="row wrap gap8 mt16">
        <text class="chip">{{ data.scene.name }}</text>
        <text class="chip">{{ data.character.name }}</text>
        <text class="chip">种子 {{ data.seed }}</text>
      </view>
    </view>

    <view v-if="loading" class="empty-box mt16">正在生成提示词…</view>
    <view v-else-if="!data" class="empty-box mt16">点击「随机配对生成」开始。</view>

    <view v-else>
      <view class="card mt16">
        <view class="row-between">
          <text class="card-title card-title-inline">场景 · {{ data.scene.name }}</text>
          <text class="chip accent">{{ data.scene.meta.aspect }}</text>
        </view>
        <view class="small muted mt8">{{ data.scene.summary }}</view>
        <view class="row wrap gap8 mt8">
          <text v-for="c in data.scene.chips" :key="c" class="chip">{{ c }}</text>
        </view>
        <view class="prompt-box mt16">{{ data.scene.full_prompt }}</view>
        <view class="row wrap gap8 mt8">
          <view class="btn primary sm" @tap="copy(data.scene.full_prompt, '场景提示词')">复制场景提示词</view>
          <view class="btn plain sm" @tap="copy(data.scene.negative_prompt, '场景负面词')">复制负面词</view>
          <view class="btn ghost sm" @tap="toggle('scene')">{{ expanded.scene ? '收起模板细节' : '查看模板细节' }}</view>
        </view>
        <view v-if="expanded.scene" class="mt16">
          <view v-for="s in data.scene.sections" :key="s.label" class="section-block">
            <view class="section-label">{{ s.label }}</view>
            <view class="section-text">{{ s.content }}</view>
          </view>
          <view class="section-block">
            <view class="section-label">负面提示词</view>
            <view class="section-text">{{ data.scene.negative_prompt }}</view>
          </view>
        </view>
      </view>

      <view class="card mt16">
        <view class="row-between">
          <text class="card-title card-title-inline">人物 · {{ data.character.name }}</text>
          <text class="chip accent">{{ data.character.meta.layout || '六视图' }}</text>
        </view>
        <view class="small muted mt8">{{ data.character.summary }}</view>
        <view class="row wrap gap8 mt8">
          <text v-for="c in data.character.chips" :key="c" class="chip">{{ c }}</text>
        </view>
        <view class="prompt-box mt16">{{ data.character.full_prompt }}</view>
        <view class="row wrap gap8 mt8">
          <view class="btn primary sm" @tap="copy(data.character.full_prompt, '人物提示词')">复制人物提示词</view>
          <view class="btn plain sm" @tap="copy(data.character.negative_prompt, '人物负面词')">复制负面词</view>
          <view class="btn ghost sm" @tap="toggle('character')">{{ expanded.character ? '收起模板细节' : '查看模板细节' }}</view>
        </view>
        <view v-if="expanded.character" class="mt16">
          <view v-for="s in data.character.sections" :key="s.label" class="section-block">
            <view class="section-label">{{ s.label }}</view>
            <view class="section-text">{{ s.content }}</view>
          </view>
          <view class="section-block">
            <view class="section-label">负面提示词</view>
            <view class="section-text">{{ data.character.negative_prompt }}</view>
          </view>
        </view>
      </view>

      <view class="card mt16">
        <view class="card-title">配对画面</view>
        <view class="row wrap gap8">
          <text class="chip">{{ data.pair.shot }}</text>
          <text class="chip accent">人物入画</text>
        </view>
        <view class="small muted mt8">{{ data.pair.action }}</view>
        <view class="prompt-box mt16">{{ data.pair.full_prompt }}</view>
        <view class="row wrap gap8 mt8">
          <view class="btn primary sm" @tap="copy(data.pair.full_prompt, '配对画面提示词')">复制配对画面提示词</view>
          <view class="btn plain sm" @tap="copy(data.pair.negative_prompt, '配对负面词')">复制负面词</view>
        </view>
      </view>

      <view class="small muted mt16">提示：使用 AI 工具时，正向提示词填在上面，负面提示词填到 Negative Prompt；配对画面提示词可直接作为一张电影剧照生成。</view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { reactive, ref } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { api, errorText, toast } from '@/api/http'

const data = ref<any>(null)
const busy = ref(false)
const loading = ref(true)
const expanded = reactive({ scene: false, character: false })

async function generate(opts: { scene_id?: string; character_id?: string } = {}) {
  if (busy.value) return
  busy.value = true
  if (!data.value) loading.value = true
  try {
    data.value = await api.get('/api/prompt/random', opts)
    expanded.scene = false
    expanded.character = false
  } catch (err) {
    toast(errorText(err))
  } finally {
    busy.value = false
    loading.value = false
  }
}

function openGroups() {
  uni.navigateTo({ url: '/pages/promptgen/groups' })
}

function swapScene() {
  if (!data.value) return
  generate({ character_id: data.value.character_id })
}

function swapCharacter() {
  if (!data.value) return
  generate({ scene_id: data.value.scene_id })
}

function toggle(key: 'scene' | 'character') {
  expanded[key] = !expanded[key]
}

function copy(text: string, label: string) {
  if (!text) return
  uni.setClipboardData({
    data: text,
    success: () => toast(`${label}已复制`, 'success'),
    fail: () => toast('复制失败，请长按文本手动复制'),
  })
}

function copyAll() {
  const d = data.value
  if (!d) return
  const text = [
    '【场景提示词】',
    d.scene.full_prompt,
    '',
    '【场景负面词】',
    d.scene.negative_prompt,
    '',
    '【人物提示词】',
    d.character.full_prompt,
    '',
    '【人物负面词】',
    d.character.negative_prompt,
    '',
    '【配对画面提示词】',
    d.pair.full_prompt,
    '',
    '【配对负面词】',
    d.pair.negative_prompt,
  ].join('\n')
  copy(text, '全部提示词')
}

onLoad(() => {
  generate()
})
</script>

<style scoped>
.prompt-page {
  padding-bottom: 48rpx;
}
.card-title-inline {
  margin-bottom: 0;
}
.prompt-box {
  background: #f7f4ee;
  border: 1rpx solid #e6e0d4;
  border-radius: 16rpx;
  padding: 24rpx;
  font-size: 26rpx;
  line-height: 1.7;
  color: #2f2a22;
  white-space: pre-wrap;
  word-break: break-word;
  user-select: text;
}
.section-block {
  margin-bottom: 20rpx;
}
.section-block:last-child {
  margin-bottom: 0;
}
.section-label {
  font-size: 26rpx;
  font-weight: 600;
  color: #2f5d50;
  margin-bottom: 6rpx;
}
.section-text {
  font-size: 25rpx;
  line-height: 1.65;
  color: #4a443a;
  white-space: pre-wrap;
  word-break: break-word;
}
</style>
