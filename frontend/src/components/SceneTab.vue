<template>
  <view>
    <view class="card">
      <view class="card-title">生成场景</view>
      <view class="field">
        <text class="field-label">补充要求（可选）</text>
        <textarea class="textarea" :maxlength="-1" v-model="genInstruction" placeholder="例如：需要一个雨夜的码头" />
      </view>
      <view class="field">
        <text class="field-label">数量：{{ genCount }}</text>
        <slider :value="genCount" min="1" max="5" activeColor="#2f5d50" @change="onGenCount" />
      </view>
      <view class="row wrap gap8">
        <view class="btn primary" :class="{ disabled: generating }" @tap="generate">{{ generating ? '生成中…' : '生成场景' }}</view>
        <view class="btn plain" @tap="openNew">＋ 手动添加</view>
      </view>
    </view>

    <view v-if="!scenes.length" class="empty-box mt16">还没有场景卡。可以从素材拆解得到，也可以手动添加或生成。</view>

    <view v-for="s in scenes" :key="s.id" class="card">
      <view class="row-between">
        <view class="row wrap gap8">
          <text class="card-title" style="margin: 0">{{ s.name }}</text>
          <text v-if="s.is_library" class="chip green">场景库</text>
        </view>
        <view class="row gap8">
          <text class="btn sm primary" @tap="emit('goShots', s.id)">生成分镜</text>
          <text class="btn sm plain" @tap="openEdit(s)">编辑</text>
          <text class="btn sm danger" @tap="remove(s)">删</text>
        </view>
      </view>
      <view v-if="s.tags && s.tags.length" class="row wrap gap8 mt8">
        <text v-for="(t, i) in s.tags" :key="i" class="chip">{{ t }}</text>
      </view>
      <view class="divider" />
      <view v-for="k in SCENE_ELEMENT_KEYS" :key="k" class="small kv" :class="{ muted: !s.elements?.[k] }">
        <text class="k">{{ k }}</text>{{ s.elements?.[k] || '—' }}
      </view>
      <view v-if="s.variants && s.variants.length" class="mt8">
        <text class="chip">变体 {{ s.variants.length }}</text>
        <view v-for="(v, i) in s.variants" :key="i" class="small mt8">{{ v.name }}：{{ v.description }}</view>
      </view>
    </view>

    <SheetModal v-if="showSheet" :title="editingId ? '编辑场景' : '新增场景'" @close="showSheet = false">
      <view class="field"><text class="field-label">场景名</text><input class="input" :maxlength="-1" v-model="form.name" /></view>
      <view class="field"><text class="field-label">标签（逗号分隔）</text><input class="input" :maxlength="-1" v-model="form.tags" placeholder="室内, 夜晚, 悬疑" /></view>
      <view v-for="k in SCENE_ELEMENT_KEYS" :key="k" class="field">
        <text class="field-label">{{ k }}</text>
        <textarea class="textarea" :maxlength="-1" v-model="form.elements[k]" />
      </view>
      <view class="field">
        <text class="field-label">场景变体（JSON 数组，可选）</text>
        <textarea class="textarea" :maxlength="-1" v-model="form.variantsText" placeholder='[{"name":"雨夜版","description":"..."}]' />
      </view>
      <view class="field row-between">
        <text class="field-label" style="margin: 0">加入场景库</text>
        <switch :checked="form.is_library" color="#2f5d50" @change="onLibrary" />
      </view>
      <view class="btn primary block" :class="{ disabled: busy }" @tap="save">{{ busy ? '保存中…' : '保存' }}</view>
    </SheetModal>
  </view>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { api, errorText, toast, confirmModal } from '@/api/http'
import { SCENE_ELEMENT_KEYS } from '@/api/constants'
import SheetModal from './SheetModal.vue'

const props = defineProps<{ projectId: number }>()
const emit = defineEmits(['changed', 'goShots'])

const scenes = ref<any[]>([])
const generating = ref(false)
const genInstruction = ref('')
const genCount = ref(2)
const showSheet = ref(false)
const editingId = ref<number | null>(null)
const busy = ref(false)

function emptyElements() {
  const e: Record<string, string> = {}
  SCENE_ELEMENT_KEYS.forEach((k) => { e[k] = '' })
  return e
}
const form = reactive<any>({ name: '', tags: '', elements: emptyElements(), variantsText: '', is_library: false })

function onGenCount(e: any) { genCount.value = Number(e.detail.value) }

async function load() {
  try {
    scenes.value = await api.get(`/api/projects/${props.projectId}/scenes`)
  } catch (e) {
    toast(errorText(e))
  }
}

async function generate() {
  if (generating.value) return
  generating.value = true
  try {
    const res: any = await api.post(`/api/projects/${props.projectId}/scenes/generate`, {
      instruction: genInstruction.value, count: genCount.value,
    })
    toast(`新增 ${res.created?.length || 0} 个场景`, 'success')
    await load()
    emit('changed')
  } catch (e) {
    toast(errorText(e))
  } finally {
    generating.value = false
  }
}

function openNew() {
  editingId.value = null
  Object.assign(form, { name: '', tags: '', elements: emptyElements(), variantsText: '', is_library: false })
  showSheet.value = true
}

function openEdit(s: any) {
  editingId.value = s.id
  const elements = emptyElements()
  SCENE_ELEMENT_KEYS.forEach((k) => { elements[k] = s.elements?.[k] || '' })
  Object.assign(form, {
    name: s.name || '', tags: (s.tags || []).join(', '), elements,
    variantsText: s.variants && s.variants.length ? JSON.stringify(s.variants, null, 2) : '',
    is_library: !!s.is_library,
  })
  showSheet.value = true
}

function onLibrary(e: any) { form.is_library = !!e.detail.value }

async function save() {
  if (!form.name.trim()) {
    toast('请填写场景名')
    return
  }
  let variants: any = []
  if (form.variantsText.trim()) {
    try { variants = JSON.parse(form.variantsText) } catch { toast('场景变体 JSON 格式有误'); return }
  }
  busy.value = true
  try {
    const payload = {
      name: form.name.trim(),
      tags: String(form.tags).split(/[,，]/).map((t) => t.trim()).filter(Boolean),
      elements: { ...form.elements },
      variants,
      is_library: form.is_library,
    }
    if (editingId.value) {
      await api.patch(`/api/scenes/${editingId.value}`, payload)
    } else {
      await api.post(`/api/projects/${props.projectId}/scenes`, payload)
    }
    showSheet.value = false
    toast('已保存', 'success')
    await load()
    emit('changed')
  } catch (e) {
    toast(errorText(e))
  } finally {
    busy.value = false
  }
}

async function remove(s: any) {
  const ok = await confirmModal(`删除场景「${s.name}」？`)
  if (!ok) return
  try {
    await api.del(`/api/scenes/${s.id}`)
    await load()
    emit('changed')
  } catch (e) {
    toast(errorText(e))
  }
}

onMounted(load)
</script>

<style scoped>
.kv { margin-bottom: 4rpx; }
.k { color: #8a8172; margin-right: 8rpx; }
</style>
