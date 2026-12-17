<template>
  <view>
    <view class="card">
      <view class="card-title">导出</view>
      <view class="muted small mb8">导出当前项目内容。分镜表格包含景别、运镜、描述、对白与正负提示词，可直接交给摄影/生成工具。</view>
      <view class="btn primary block mb8" @tap="download('json')">导出项目 JSON</view>
      <view class="btn block mb8" @tap="download('settings')">导出设定文档（.docx）</view>
      <view class="btn block" @tap="download('storyboard')">导出分镜表（.xlsx）</view>
    </view>

    <view class="card">
      <view class="card-title">版本快照</view>
      <view class="field">
        <text class="field-label">快照名称</text>
        <input class="input" :maxlength="-1" v-model="label" placeholder="例如：第二稿前" />
      </view>
      <view class="btn block" :class="{ disabled: saving }" @tap="saveVersion">{{ saving ? '保存中…' : '保存快照' }}</view>
      <view class="divider" />
      <view v-if="!versions.length" class="muted small">还没有快照</view>
      <view v-for="v in versions" :key="v.id" class="row-between mb8">
        <view>
          <view class="small">{{ v.label }}</view>
          <view class="mini muted">{{ formatTime(v.created_at) }}</view>
        </view>
        <text class="chip accent" @tap="viewVersion(v)">查看</text>
      </view>
    </view>

    <SheetModal v-if="viewing" :title="`快照：${viewing.label}`" @close="viewing = null">
      <view class="textarea small" style="max-height: 70vh; overflow-y: auto; white-space: pre-wrap" :maxlength="-1">{{ viewing.text }}</view>
    </SheetModal>
  </view>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { api, errorText, toast } from '@/api/http'
import { downloadFile } from '@/utils/download'
import SheetModal from './SheetModal.vue'

const props = defineProps<{ projectId: number; projectTitle?: string }>()

const versions = ref<any[]>([])
const label = ref('')
const saving = ref(false)
const viewing = ref<any>(null)

function formatTime(iso: string) {
  return iso ? iso.replace('T', ' ').slice(0, 16) : ''
}

function download(type: 'json' | 'settings' | 'storyboard') {
  const base = (props.projectTitle || 'project').replace(/[\\/:*?"<>|]/g, '_')
  if (type === 'json') downloadFile(`/api/projects/${props.projectId}/export/project`, `${base}.json`)
  else if (type === 'settings') downloadFile(`/api/projects/${props.projectId}/export/settings`, `settings_${props.projectId}.docx`)
  else downloadFile(`/api/projects/${props.projectId}/export/storyboard`, `storyboard_${props.projectId}.xlsx`)
  toast('已开始下载')
}

async function loadVersions() {
  try {
    versions.value = await api.get(`/api/projects/${props.projectId}/versions`)
  } catch (e) {
    toast(errorText(e))
  }
}

async function saveVersion() {
  if (saving.value) return
  saving.value = true
  try {
    await api.post(`/api/projects/${props.projectId}/versions`, { label: label.value.trim() || '快照' })
    label.value = ''
    toast('快照已保存', 'success')
    await loadVersions()
  } catch (e) {
    toast(errorText(e))
  } finally {
    saving.value = false
  }
}

async function viewVersion(v: any) {
  try {
    const data = await api.get(`/api/versions/${v.id}`)
    viewing.value = { label: v.label, text: JSON.stringify(data.snapshot, null, 2) }
  } catch (e) {
    toast(errorText(e))
  }
}

onMounted(loadVersions)
</script>
