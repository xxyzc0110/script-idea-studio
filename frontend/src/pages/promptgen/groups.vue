<template>
  <view class="page">
    <view class="hero">
      <view class="hero-title">模板组管理</view>
      <view class="hero-sub">添加自己的场景组与人物组，随机配对时会一起参与</view>
    </view>

    <view class="card">
      <view class="row wrap gap8">
        <view class="btn sm" :class="kind === 'scene' ? 'primary' : 'plain'" @tap="switchKind('scene')">场景组</view>
        <view class="btn sm" :class="kind === 'character' ? 'primary' : 'plain'" @tap="switchKind('character')">人物组</view>
        <view class="btn primary sm" style="margin-left: auto" @tap="openAdd">＋ 添加{{ kindLabel }}组</view>
      </view>
      <view class="small muted mt16">
        内置 {{ builtin.scenes }} 个场景组、{{ builtin.characters }} 个人物组；下面是你添加的自定义{{ kindLabel }}组，会一起参与随机配对。
      </view>
    </view>

    <view v-if="loading" class="empty-box mt16">加载中…</view>
    <view v-else-if="!groups.length" class="empty-box mt16">
      还没有自定义{{ kindLabel }}组。点击「＋ 添加{{ kindLabel }}组」，把你的提示词存成一组，以后随机配对就会抽到它。
    </view>

    <view v-else>
      <view v-for="g in groups" :key="g.id" class="card mt16">
        <view class="row-between">
          <text class="card-title card-title-inline">{{ g.name }}</text>
          <text class="small danger-text" @tap.stop="remove(g)">删除</text>
        </view>
        <view v-if="g.summary" class="small muted mt8">{{ g.summary }}</view>
        <view class="row wrap gap8 mt8">
          <text class="chip accent">自定义{{ kindLabel }}组</text>
          <text v-if="g.negative" class="chip">含负面词</text>
          <text v-if="g.pair_desc" class="chip">含配对描述</text>
        </view>
        <view class="prompt-toggle mt16" @tap="toggleExpand(g.id)">
          <text class="section-label">{{ expandedId === g.id ? '收起提示词' : '查看提示词正文' }}</text>
          <view v-if="expandedId === g.id" class="prompt-box mt8">{{ g.prompt }}</view>
          <view v-if="expandedId === g.id && g.pair_desc" class="mt8">
            <view class="section-label">配对画面描述</view>
            <view class="section-text">{{ g.pair_desc }}</view>
          </view>
          <view v-if="expandedId === g.id && g.negative" class="mt8">
            <view class="section-label">负面提示词</view>
            <view class="section-text">{{ g.negative }}</view>
          </view>
        </view>
      </view>
    </view>

    <SheetModal v-if="showAdd" :title="`添加${kindLabel}组`" @close="closeAdd">
      <view class="field">
        <text class="field-label">从文档导入提示词（可选）</text>
        <view class="btn plain sm" :class="{ disabled: importing }" @tap="pickDoc">{{ importing ? '正在识别…' : '📄 选择文档并识别提示词' }}</view>
        <view class="doc-hint mt8">支持 txt / md / docx / pdf。识别出的文字会填入下方「提示词正文」，可继续修改。</view>
        <view v-if="docName" class="doc-hint mt8">已识别「{{ docName }}」共 {{ docLength }} 字。</view>
        <view v-if="candidates.length" class="mt8">
          <text class="doc-hint">识别到 {{ candidates.length }} 段候选提示词，点击只填入该段，不点选则使用全文：</text>
          <view class="cand-list mt8">
            <view v-for="(b, i) in candidates" :key="i" class="chip cand-chip" @tap="useCandidate(b)">{{ b.title }}</view>
          </view>
        </view>
      </view>
      <view class="field mt16">
        <text class="field-label">组名称</text>
        <input class="input" :maxlength="-1" v-model="form.name" @input="nameAuto = false" :placeholder="kind === 'scene' ? '例如：雨夜医院走廊' : '例如：30岁女医生'" />
      </view>
      <view class="field mt16">
        <text class="field-label">简介（可选）</text>
        <input class="input" :maxlength="-1" v-model="form.summary" placeholder="一句话说明这组是什么样，会显示在卡片上" />
      </view>
      <view class="field mt16">
        <text class="field-label">提示词正文</text>
        <textarea class="textarea tall" :maxlength="-1" v-model="form.prompt" :placeholder="kind === 'scene' ? '粘贴完整的场景画面提示词' : '粘贴完整的角色提示词，可包含外貌、服装、六视图排版等要求'" />
      </view>
      <view class="field mt16">
        <text class="field-label">配对画面描述（可选）</text>
        <textarea class="textarea" :maxlength="-1" v-model="form.pair_desc" :placeholder="kind === 'scene' ? '生成配对画面时注入场景描述，例如空间构成与陈设；留空则使用提示词正文' : '生成配对画面时注入人物外观描述；留空则使用提示词正文'" />
      </view>
      <view class="field mt16">
        <text class="field-label">负面提示词（可选）</text>
        <textarea class="textarea" :maxlength="-1" v-model="form.negative" placeholder="留空则使用内置默认禁止项" />
      </view>
      <view class="btn primary block mt16" :class="{ disabled: busy || importing }" @tap="save">{{ busy ? '保存中…' : '保存' }}</view>
    </SheetModal>
  </view>
</template>

<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { API_BASE, api, confirmModal, errorText, toast } from '@/api/http'
import SheetModal from '@/components/SheetModal.vue'

const kind = ref<'scene' | 'character'>('scene')
const groups = ref<any[]>([])
const loading = ref(true)
const busy = ref(false)
const showAdd = ref(false)
const expandedId = ref<number | null>(null)
const importing = ref(false)
const candidates = ref<any[]>([])
const docName = ref('')
const docLength = ref(0)
const nameAuto = ref(false)
const builtin = reactive({ scenes: 0, characters: 0 })
const form = reactive({ name: '', summary: '', prompt: '', pair_desc: '', negative: '' })

const kindLabel = computed(() => (kind.value === 'scene' ? '场景' : '人物'))

function resetForm() {
  form.name = ''
  form.summary = ''
  form.prompt = ''
  form.pair_desc = ''
  form.negative = ''
  candidates.value = []
  docName.value = ''
  docLength.value = 0
  nameAuto.value = false
}

function pickDoc() {
  if (importing.value) return
  // #ifdef H5
  uni.chooseFile({
    count: 1,
    extension: ['.txt', '.md', '.docx', '.pdf'],
    success: (res: any) => {
      const f = res.tempFiles && res.tempFiles[0]
      if (f) uploadDoc(f)
    },
    fail: () => {},
  })
  // #endif
  // #ifdef MP-WEIXIN
  uni.chooseMessageFile({
    count: 1,
    type: 'file',
    extension: ['.txt', '.md', '.docx', '.pdf'],
    success: (res: any) => {
      const f = res.tempFiles && res.tempFiles[0]
      if (f) uploadDoc(f)
    },
    fail: () => {},
  })
  // #endif
  // #ifndef H5
  // #ifndef MP-WEIXIN
  toast('当前端暂不支持选择文件，请直接粘贴提示词文本')
  // #endif
  // #endif
}

function uploadDoc(f: any) {
  importing.value = true
  uni.uploadFile({
    url: `${API_BASE}/api/prompt/extract`,
    filePath: f.path || '',
    name: 'file',
    success: (res: any) => {
      let data: any = res.data
      try { data = typeof data === 'string' ? JSON.parse(data) : data } catch { /* ignore */ }
      if (res.statusCode >= 400) {
        toast(data?.detail ? String(data.detail) : '识别失败')
      } else {
        applyExtract(data)
      }
    },
    fail: (err: any) => toast(errorText(err)),
    complete: () => { importing.value = false },
  })
}

function applyExtract(data: any) {
  const text = String(data?.text || '')
  form.prompt = text
  candidates.value = Array.isArray(data?.blocks) ? data.blocks : []
  if (!form.name.trim()) {
    form.name = String(data?.title_hint || '')
    nameAuto.value = true
  }
  docName.value = String(data?.filename || '')
  docLength.value = Number(data?.length) || text.length
  toast(`已识别 ${docLength.value} 字`, 'success')
}

function useCandidate(b: any) {
  form.prompt = String(b?.content || '')
  if (!form.name.trim() || nameAuto.value) {
    form.name = String(b?.title || '')
    nameAuto.value = true
  }
  toast('已填入该段提示词', 'success')
}

async function load() {
  loading.value = true
  try {
    const res = await api.get('/api/prompt/groups', { kind: kind.value })
    groups.value = res.groups || []
    if (res.builtin) {
      builtin.scenes = res.builtin.scenes || 0
      builtin.characters = res.builtin.characters || 0
    }
  } catch (err) {
    toast(errorText(err))
  } finally {
    loading.value = false
  }
}

function switchKind(next: 'scene' | 'character') {
  if (kind.value === next) return
  kind.value = next
  expandedId.value = null
  load()
}

function toggleExpand(id: number) {
  expandedId.value = expandedId.value === id ? null : id
}

function openAdd() {
  resetForm()
  showAdd.value = true
}

function closeAdd() {
  if (busy.value || importing.value) return
  showAdd.value = false
}

async function save() {
  if (busy.value) return
  const name = form.name.trim()
  const prompt = form.prompt.trim()
  if (!name) {
    toast('请填写组名称')
    return
  }
  if (!prompt) {
    toast('请填写提示词正文')
    return
  }
  busy.value = true
  try {
    await api.post('/api/prompt/groups', {
      kind: kind.value,
      name,
      summary: form.summary.trim(),
      prompt,
      pair_desc: form.pair_desc.trim(),
      negative: form.negative.trim(),
    })
    toast('已添加', 'success')
    showAdd.value = false
    await load()
  } catch (err) {
    toast(errorText(err))
  } finally {
    busy.value = false
  }
}

async function remove(g: any) {
  const ok = await confirmModal(`删除${kindLabel.value}组「${g.name}」？删除后不再参与随机配对。`)
  if (!ok) return
  try {
    await api.del(`/api/prompt/groups/${g.id}`)
    if (expandedId.value === g.id) expandedId.value = null
    toast('已删除', 'success')
    await load()
  } catch (err) {
    toast(errorText(err))
  }
}

onShow(() => {
  load()
})
</script>

<style scoped>
.card-title-inline {
  margin-bottom: 0;
}
.danger-text {
  color: #b6492e;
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
.doc-hint {
  font-size: 24rpx;
  line-height: 1.6;
  color: #7a7264;
}
.cand-list {
  display: flex;
  flex-wrap: wrap;
  gap: 12rpx;
}
.cand-chip {
  max-width: 100%;
  white-space: normal;
  word-break: break-all;
  line-height: 1.5;
}
</style>
