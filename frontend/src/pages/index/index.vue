<template>
  <view class="page">
    <view class="hero">
      <view class="hero-title">剧本思路工坊</view>
      <view class="hero-sub">小说 / 剧本结构拆解 · 走向推演 · 人物场景道具 · 专业分镜 · 画风提示词</view>
    </view>

    <view class="row-between mt16">
      <text class="section-title">我的项目</text>
      <view class="btn sm primary" @tap="openNew">＋ 新建项目</view>
    </view>

    <view v-if="loading" class="empty-box mt16">加载中…</view>
    <view v-else-if="!projects.length" class="empty-box mt16">
      还没有项目。点击「新建项目」，填入你的故事设定开始创作。
    </view>

    <view v-for="p in projects" :key="p.id" class="card project-card" @tap="openProject(p)">
      <view class="row-between">
        <text class="proj-title">{{ p.title }}</text>
        <text class="chip accent">{{ p.genre }}</text>
      </view>
      <view class="row wrap gap8 mt8">
        <text class="chip">{{ p.episode_count }} 集</text>
        <text class="chip">每集 {{ p.episode_minutes }} 分钟</text>
        <text class="chip">{{ p.art_style }}</text>
        <text class="chip">新颖度 {{ p.novelty }}</text>
      </view>
      <view v-if="p.synopsis" class="small muted mt8">{{ p.synopsis.slice(0, 80) }}{{ p.synopsis.length > 80 ? '…' : '' }}</view>
      <view class="row-between mt8">
        <text class="mini muted">{{ formatTime(p.updated_at) }}</text>
        <text class="mini danger-text" @tap.stop="removeProject(p)">删除</text>
      </view>
    </view>

    <SheetModal v-if="showSheet" title="新建项目" @close="showSheet = false">
      <view class="field">
        <text class="field-label">项目名称</text>
        <input class="input" :maxlength="-1" v-model="form.title" placeholder="例如：雾港来信" />
      </view>
      <view class="field">
        <text class="field-label">故事类型</text>
        <picker :range="GENRES" :value="genreIndex" @change="onGenre">
          <view class="input">{{ GENRES[genreIndex] }}</view>
        </picker>
      </view>
      <view class="row gap8">
        <view class="field" style="flex: 1">
          <text class="field-label">集数</text>
          <input class="input" type="number" v-model="form.episode_count" />
        </view>
        <view class="field" style="flex: 1">
          <text class="field-label">每集分钟数</text>
          <input class="input" type="number" v-model="form.episode_minutes" />
        </view>
      </view>
      <view class="field">
        <text class="field-label">画风</text>
        <picker :range="ART_STYLES" :value="styleIndex" @change="onStyle">
          <view class="input">{{ ART_STYLES[styleIndex] }}</view>
        </picker>
      </view>
      <view class="field">
        <text class="field-label">故事简介</text>
        <textarea class="textarea" :maxlength="-1" v-model="form.synopsis" placeholder="一句话或几句话说明故事钩子" />
      </view>
      <view class="field">
        <text class="field-label">新颖度：{{ form.novelty }}</text>
        <slider :value="form.novelty" min="0" max="100" activeColor="#2f5d50" @change="onNovelty" />
      </view>
      <view class="btn primary block" :class="{ disabled: busy }" @tap="createProject">{{ busy ? '创建中…' : '创建并进入' }}</view>
    </SheetModal>
  </view>
</template>

<script setup lang="ts">
import { reactive, ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { api, errorText, toast, confirmModal } from '@/api/http'
import { ART_STYLES, GENRES } from '@/api/constants'
import SheetModal from '@/components/SheetModal.vue'

const projects = ref<any[]>([])
const loading = ref(false)
const showSheet = ref(false)
const busy = ref(false)
const genreIndex = ref(0)
const styleIndex = ref(0)
const form = reactive({
  title: '', episode_count: '6', episode_minutes: '3', synopsis: '', novelty: 50,
})

function formatTime(iso: string) {
  return iso ? iso.replace('T', ' ').slice(0, 16) : ''
}

async function load() {
  loading.value = true
  try {
    projects.value = await api.get('/api/projects')
  } catch (e) {
    toast(errorText(e))
  } finally {
    loading.value = false
  }
}

function openNew() {
  Object.assign(form, { title: '', episode_count: '6', episode_minutes: '3', synopsis: '', novelty: 50 })
  genreIndex.value = 0
  styleIndex.value = 0
  showSheet.value = true
}

function onGenre(e: any) { genreIndex.value = Number(e.detail.value) }
function onStyle(e: any) { styleIndex.value = Number(e.detail.value) }
function onNovelty(e: any) { form.novelty = Number(e.detail.value) }

async function createProject() {
  if (!form.title.trim()) {
    toast('请填写项目名称')
    return
  }
  busy.value = true
  try {
    const p = await api.post('/api/projects', {
      title: form.title.trim(),
      genre: GENRES[genreIndex.value],
      episode_count: Math.max(1, Number(form.episode_count) || 1),
      episode_minutes: Math.max(1, Number(form.episode_minutes) || 3),
      art_style: ART_STYLES[styleIndex.value],
      synopsis: form.synopsis,
      novelty: form.novelty,
    })
    showSheet.value = false
    uni.navigateTo({ url: `/pages/project/project?id=${p.id}` })
  } catch (e) {
    toast(errorText(e))
  } finally {
    busy.value = false
  }
}

function openProject(p: any) {
  uni.navigateTo({ url: `/pages/project/project?id=${p.id}` })
}

async function removeProject(p: any) {
  const ok = await confirmModal(`删除项目「${p.title}」？其下所有章节、事件点、人物、场景、道具、分镜都会一起删除，且不可恢复。`)
  if (!ok) return
  try {
    await api.del(`/api/projects/${p.id}`)
    toast('已删除')
    await load()
  } catch (e) {
    toast(errorText(e))
  }
}

onShow(() => { load() })
</script>

<style scoped>
.hero {
  background: linear-gradient(135deg, #2f5d50 0%, #3f7a68 100%);
  border-radius: 24rpx;
  padding: 36rpx 28rpx;
  color: #fff;
}
.hero-title { font-size: 44rpx; font-weight: 800; letter-spacing: 2rpx; }
.hero-sub { font-size: 24rpx; opacity: 0.85; margin-top: 12rpx; line-height: 1.6; }
.section-title { font-size: 32rpx; font-weight: 700; }
.proj-title { font-size: 32rpx; font-weight: 700; }
.project-card { margin-top: 20rpx; }
.danger-text { color: #b5462f; }
</style>

