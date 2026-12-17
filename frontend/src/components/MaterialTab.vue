<template>
  <view>
    <view class="card">
      <view class="card-title">导入素材</view>
      <view class="muted small mb8">支持的格式：txt / md / docx / pdf（20MB 以内）。H5 可直接选文件；微信小程序可从聊天记录选择文件；任何端都可以粘贴文本。上传的素材只用于本项目的结构拆解与重构，注意素材授权。</view>
      <view class="row wrap gap8">
        <view class="btn primary" :class="{ disabled: uploading }" @tap="pickFile">{{ uploading ? '上传中…' : '上传文件' }}</view>
        <view class="btn plain" @tap="showPaste = !showPaste">{{ showPaste ? '收起粘贴' : '粘贴文本' }}</view>
      </view>
      <view v-if="showPaste" class="mt16">
        <view class="field">
          <text class="field-label">素材名称</text>
          <input class="input" :maxlength="-1" v-model="paste.name" placeholder="例如：我的旧稿.txt" />
        </view>
        <view class="field">
          <text class="field-label">正文内容</text>
          <textarea class="textarea" :maxlength="-1" v-model="paste.content" placeholder="直接粘贴小说或剧本文本" />
        </view>
        <view class="btn primary block" :class="{ disabled: uploading }" @tap="createPaste">保存为素材</view>
      </view>
    </view>

    <view v-if="!materials.length" class="empty-box mt16">还没有素材。导入一段小说或剧本后，点击「结构拆解」生成章节与事件点。</view>

    <view v-for="m in materials" :key="m.id" class="card">
      <view class="row-between">
        <text class="card-title" style="margin: 0">{{ m.name }}</text>
        <view class="row gap8">
          <text class="chip">{{ m.format }}</text>
          <text class="chip" :class="m.status === 'decomposed' ? 'green' : ''">{{ statusLabel(m.status) }}</text>
        </view>
      </view>
      <view v-if="m.summary" class="small muted mt8">{{ m.summary }}</view>
      <view class="small muted mt8">{{ m.content.length }} 字</view>
      <view class="textarea small mt8" style="max-height: 240rpx; overflow-y: auto; white-space: pre-wrap" :maxlength="-1">{{ m.content.slice(0, 400) }}{{ m.content.length > 400 ? '…' : '' }}</view>
      <view class="row wrap gap8 mt16">
        <view class="btn sm primary" :class="{ disabled: busyId === m.id }" @tap="decompose(m)">{{ busyId === m.id ? '拆解中…' : '结构拆解' }}</view>
        <view class="btn sm" @tap="openReconstruct(m)">重构</view>
        <view class="btn sm plain" @tap="toggleContent(m)">{{ expandedId === m.id ? '收起原文' : '查看原文' }}</view>
        <view class="btn sm danger" @tap="remove(m)">删除</view>
      </view>
      <view v-if="expandedId === m.id" class="textarea small mt8" style="max-height: 480rpx; overflow-y: auto; white-space: pre-wrap" :maxlength="-1">{{ m.content }}</view>
    </view>

    <SheetModal v-if="reconstructTarget" :title="`重构：${reconstructTarget.name}`" @close="closeReconstruct">
      <view class="field">
        <text class="field-label">重构模式</text>
        <picker :range="RECONSTRUCT_MODES" :value="reconstructModeIndex" @change="onModeChange">
          <view class="input">{{ RECONSTRUCT_MODES[reconstructModeIndex]?.label }}</view>
        </picker>
      </view>
      <view class="field">
        <text class="field-label">重构要求（可选）</text>
        <textarea class="textarea" :maxlength="-1" v-model="reconstructInstruction" placeholder="例如：保留三角关系，但把背景换成民国" />
      </view>
      <view class="btn primary block" :class="{ disabled: reconstructing }" @tap="runReconstruct">{{ reconstructing ? '重构中…' : '开始重构' }}</view>
      <view v-if="reconstructResult" class="mt16">
        <view class="divider" />
        <view class="card-title">{{ reconstructResult.new_title }}</view>
        <view class="small muted">引擎：{{ reconstructResult.engine === 'llm' ? '大模型' : '本地规则' }} · 相似度：{{ Math.round((reconstructResult.similarity || 0) * 100) }}%</view>
        <view v-if="reconstructResult.logline" class="small mt8">{{ reconstructResult.logline }}</view>
        <view class="mt8">
          <view v-for="(o, i) in (reconstructResult.outline || [])" :key="i" class="small">· {{ o }}</view>
        </view>
        <view v-if="reconstructResult.copyright_note" class="small muted mt8">{{ reconstructResult.copyright_note }}</view>
        <view class="row wrap gap8 mt8">
          <view v-for="(b, i) in (reconstructResult.beats || [])" :key="i" class="chip">{{ b.function_tag ? b.function_tag + ' · ' : '' }}{{ b.title }}</view>
        </view>
      </view>
    </SheetModal>
  </view>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { API_BASE, api, errorText, toast, confirmModal } from '@/api/http'
import { RECONSTRUCT_MODES } from '@/api/constants'
import SheetModal from './SheetModal.vue'

const props = defineProps<{ projectId: number; onUploadFile?: (f: any) => void }>()
const emit = defineEmits(['changed'])

const materials = ref<any[]>([])
const uploading = ref(false)
const showPaste = ref(false)
const paste = reactive({ name: '', content: '' })
const busyId = ref<number | null>(null)
const expandedId = ref<number | null>(null)
const reconstructTarget = ref<any>(null)
const reconstructModeIndex = ref(0)
const reconstructInstruction = ref('')
const reconstructing = ref(false)
const reconstructResult = ref<any>(null)

function statusLabel(s: string) {
  if (s === 'decomposed') return '已拆解'
  if (s === 'reconstructed') return '已重构'
  return '待拆解'
}

async function load() {
  try {
    materials.value = await api.get(`/api/projects/${props.projectId}/materials`)
  } catch (e) {
    toast(errorText(e))
  }
}

function pickFile() {
  // #ifdef H5
  uni.chooseFile({
    count: 1,
    extension: ['.txt', '.md', '.docx', '.pdf'],
    success: (res: any) => {
      const f = res.tempFiles && res.tempFiles[0]
      if (f) uploadFile(f)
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
      if (f) uploadFile(f)
    },
    fail: () => {},
  })
  // #endif
  // #ifndef H5
  // #ifndef MP-WEIXIN
  toast('当前端请使用「粘贴文本」方式导入')
  // #endif
  // #endif
}

function uploadFile(f: any) {
  uploading.value = true
  uni.uploadFile({
    url: `${API_BASE}/api/projects/${props.projectId}/materials/upload`,
    filePath: f.path || '',
    name: 'file',
    formData: f.name ? { name: f.name } : undefined,
    success: (res: any) => {
      let data: any = res.data
      try { data = typeof data === 'string' ? JSON.parse(data) : data } catch { /* ignore */ }
      if (res.statusCode >= 400) {
        toast(data?.detail ? String(data.detail) : '上传失败')
      } else {
        toast('上传成功', 'success')
        load()
        emit('changed')
      }
    },
    fail: (err: any) => toast(errorText(err)),
    complete: () => { uploading.value = false },
  })
}

async function createPaste() {
  if (!paste.name.trim() || !paste.content.trim()) {
    toast('请填写素材名称与正文')
    return
  }
  uploading.value = true
  try {
    await api.post(`/api/projects/${props.projectId}/materials`, {
      name: paste.name.trim(), content: paste.content, format: 'txt', copyright_source: 'team',
    })
    paste.name = ''
    paste.content = ''
    showPaste.value = false
    toast('已保存素材', 'success')
    await load()
    emit('changed')
  } catch (e) {
    toast(errorText(e))
  } finally {
    uploading.value = false
  }
}

async function decompose(m: any) {
  if (busyId.value) return
  busyId.value = m.id
  try {
    const res: any = await api.post(`/api/materials/${m.id}/decompose`)
    toast(`拆解完成：${res.chapters?.length || 0} 章 / ${res.beats?.length || 0} 事件点`, 'success')
    await load()
    emit('changed')
  } catch (e) {
    toast(errorText(e))
  } finally {
    busyId.value = null
  }
}

function openReconstruct(m: any) {
  reconstructTarget.value = m
  reconstructModeIndex.value = 0
  reconstructInstruction.value = ''
  reconstructResult.value = null
}

function closeReconstruct() {
  reconstructTarget.value = null
}

function onModeChange(e: any) {
  reconstructModeIndex.value = Number(e.detail.value)
}

async function runReconstruct() {
  if (!reconstructTarget.value || reconstructing.value) return
  reconstructing.value = true
  try {
    const mode = RECONSTRUCT_MODES[reconstructModeIndex.value]?.value || 'structure_reuse'
    reconstructResult.value = await api.post(`/api/materials/${reconstructTarget.value.id}/reconstruct`, {
      mode, instruction: reconstructInstruction.value,
    })
    toast('重构完成', 'success')
  } catch (e) {
    toast(errorText(e))
  } finally {
    reconstructing.value = false
  }
}

function toggleContent(m: any) {
  expandedId.value = expandedId.value === m.id ? null : m.id
}

async function remove(m: any) {
  const ok = await confirmModal(`删除素材「${m.name}」？关联的拆解章节不会自动删除。`)
  if (!ok) return
  try {
    await api.del(`/api/materials/${m.id}`)
    await load()
    emit('changed')
  } catch (e) {
    toast(errorText(e))
  }
}

onMounted(load)
</script>
