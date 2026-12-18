<template>
  <view class="page">
    <view class="hero">
      <view class="hero-title">剧本思路工坊</view>
      <view class="hero-sub">小说 / 剧本结构拆解 · 走向推演 · 人物场景道具 · 专业分镜 · 画风提示词</view>
    </view>

    <view class="card import-card">
      <view class="card-title">已有小说 / 剧本原稿？</view>
      <view class="small muted">导入 txt / md / docx / pdf 原稿，自动创建项目并拆解章节、事件点、人物、场景与道具。</view>
      <view class="btn primary block mt16" @tap="openImport">导入原稿并自动分析</view>
    </view>

    <view class="card prompt-entry mt16" @tap="openPrompt">
      <view class="row-between">
        <view class="grow">
          <view class="card-title" style="margin-bottom: 0">随机配对提示词</view>
          <view class="small muted mt8">场景空镜 × 人物六视图，一键生成可直接给 AI 的文生图提示词</view>
        </view>
        <text class="chip accent" style="margin-left: 16rpx">新功能</text>
      </view>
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

    <SheetModal v-if="showImport" title="导入原稿" @close="closeImport">
      <view class="field">
        <text class="field-label">原稿文件</text>
        <view class="row wrap gap8">
          <view class="btn plain" :class="{ disabled: importing }" @tap="pickImportFile">{{ importFile ? '重新选择文件' : '选择原稿文件' }}</view>
          <text v-if="importFile" class="small muted" style="align-self: center">{{ importFile.name }}（{{ sizeText(importFile.size) }}）</text>
          <text v-else class="small muted" style="align-self: center">支持 txt / md / docx / pdf，20MB 以内</text>
        </view>
      </view>
      <view class="field">
        <text class="field-label">项目名称</text>
        <input class="input" :maxlength="-1" v-model="importForm.title" placeholder="默认使用原稿文件名，可修改" />
      </view>
      <view class="row gap8">
        <view class="field" style="flex: 1">
          <text class="field-label">故事类型</text>
          <picker :range="GENRES" :value="importGenreIndex" @change="onImportGenre">
            <view class="input">{{ GENRES[importGenreIndex] }}</view>
          </picker>
        </view>
        <view class="field" style="flex: 1">
          <text class="field-label">画风</text>
          <picker :range="ART_STYLES" :value="importStyleIndex" @change="onImportStyle">
            <view class="input">{{ ART_STYLES[importStyleIndex] }}</view>
          </picker>
        </view>
      </view>
      <view class="field">
        <text class="field-label">或者直接粘贴原稿正文</text>
        <textarea class="textarea" :maxlength="-1" v-model="importForm.paste" placeholder="没有文件时，可直接把小说或剧本正文粘贴到这里" />
      </view>
      <view class="small muted mb8">导入后会自动拆解为章节与事件点，并提取人物、场景、道具；之后还能在项目里做走向推演和重构。</view>
      <view class="btn primary block" :class="{ disabled: importing }" @tap="runImport">{{ importing ? '导入并分析中…' : '导入并分析' }}</view>
    </SheetModal>
  </view>
</template>

<script setup lang="ts">
import { reactive, ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { API_BASE, api, errorText, toast, confirmModal } from '@/api/http'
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

const showImport = ref(false)
const importing = ref(false)
const importGenreIndex = ref(0)
const importStyleIndex = ref(0)
const importFile = ref<any>(null)
const importForm = reactive({ title: '', paste: '' })

function sizeText(size: number) {
  if (!size) return '未知大小'
  if (size > 1024 * 1024) return `${(size / 1024 / 1024).toFixed(1)}MB`
  return `${Math.max(1, Math.round(size / 1024))}KB`
}

function fileStem(name: string) {
  const n = (name || '').trim()
  const i = n.lastIndexOf('.')
  return i > 0 ? n.slice(0, i) : n || '导入原稿'
}

function openPrompt() {
  uni.navigateTo({ url: '/pages/promptgen/prompt' })
}

function openImport() {
  importFile.value = null
  importForm.title = ''
  importForm.paste = ''
  importGenreIndex.value = 0
  importStyleIndex.value = 0
  showImport.value = true
}

function closeImport() {
  if (importing.value) return
  showImport.value = false
}

function pickImportFile() {
  if (importing.value) return
  const onPick = (res: any) => {
    const f = res.tempFiles && res.tempFiles[0]
    if (!f) return
    const prevStem = importFile.value ? fileStem(importFile.value.name || '') : ''
    importFile.value = f
    if (!importForm.title.trim() || importForm.title === prevStem) {
      importForm.title = fileStem(f.name)
    }
  }
  // #ifdef H5
  uni.chooseFile({
    count: 1,
    extension: ['.txt', '.md', '.docx', '.pdf'],
    success: onPick,
    fail: () => {},
  })
  // #endif
  // #ifdef MP-WEIXIN
  uni.chooseMessageFile({
    count: 1,
    type: 'file',
    extension: ['.txt', '.md', '.docx', '.pdf'],
    success: onPick,
    fail: () => {},
  })
  // #endif
  // #ifndef H5
  // #ifndef MP-WEIXIN
  toast('当前端请使用「粘贴原稿正文」方式导入')
  // #endif
  // #endif
}

function onImportGenre(e: any) { importGenreIndex.value = Number(e.detail.value) }
function onImportStyle(e: any) { importStyleIndex.value = Number(e.detail.value) }

function uploadMaterialFile(projectId: number, f: any): Promise<any> {
  return new Promise((resolve, reject) => {
    uni.uploadFile({
      url: `${API_BASE}/api/projects/${projectId}/materials/upload`,
      filePath: f.path || '',
      name: 'file',
      formData: f.name ? { name: f.name } : undefined,
      success: (res: any) => {
        let data: any = res.data
        try { data = typeof data === 'string' ? JSON.parse(data) : data } catch { /* ignore */ }
        if (res.statusCode >= 400) {
          reject(new Error(data?.detail ? String(data.detail) : `上传失败 (${res.statusCode})`))
        } else {
          resolve(data)
        }
      },
      fail: (err: any) => reject(new Error(err?.errMsg || '上传失败')),
    })
  })
}

async function runImport() {
  if (importing.value) return
  if (!importFile.value && !importForm.paste.trim()) {
    toast('请选择原稿文件或粘贴原稿正文')
    return
  }
  const title = importForm.title.trim() || fileStem(importFile.value?.name || '') || '导入原稿'
  importing.value = true
  let project: any = null
  try {
    project = await api.post('/api/projects', {
      title,
      genre: GENRES[importGenreIndex.value],
      episode_count: 6,
      episode_minutes: 3,
      art_style: ART_STYLES[importStyleIndex.value],
      synopsis: '',
      novelty: 50,
    })
    let material: any
    if (importFile.value) {
      material = await uploadMaterialFile(project.id, importFile.value)
    } else {
      material = await api.post(`/api/projects/${project.id}/materials`, {
        name: `${title}.txt`,
        content: importForm.paste,
        format: 'txt',
        copyright_source: 'team',
      })
    }
    const res: any = await api.post(`/api/materials/${material.id}/decompose`)
    toast(`拆解完成：${res.chapters?.length || 0} 章 / ${res.beats?.length || 0} 事件点${res?.engine === 'local' ? ' · 本地规则' : ''}`, 'success')
    showImport.value = false
    uni.navigateTo({ url: `/pages/project/project?id=${project.id}` })
  } catch (e) {
    const msg = errorText(e)
    if (project) {
      toast(`项目已创建，但导入分析未完成：${msg}`)
      showImport.value = false
      uni.navigateTo({ url: `/pages/project/project?id=${project.id}` })
    } else {
      toast(msg)
    }
  } finally {
    importing.value = false
  }
}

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
.import-card { margin-top: 20rpx; }
.section-title { font-size: 32rpx; font-weight: 700; }
.proj-title { font-size: 32rpx; font-weight: 700; }
.project-card { margin-top: 20rpx; }
.danger-text { color: #b5462f; }
</style>

