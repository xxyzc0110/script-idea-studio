<template>
  <view>
    <view class="card">
      <view class="card-title">专业摄影分镜</view>
      <view class="field">
        <text class="field-label">场景</text>
        <picker :range="sceneLabels" :value="sceneIndex" @change="onSceneChange">
          <view class="input">{{ sceneLabels[sceneIndex] || '暂无场景' }}</view>
        </picker>
        <view v-if="!scenes.length" class="muted mini mt8">还没有场景，请先在「场景」页添加或从素材拆解</view>
      </view>
      <view class="field">
        <text class="field-label">分镜要求（可选）</text>
        <textarea class="textarea" :maxlength="-1" v-model="genInstruction" placeholder="例如：强调人物心理压迫感，多用近景与过肩" />
      </view>
      <view class="field">
        <text class="field-label">镜头数量：{{ genCount }}</text>
        <slider :value="genCount" min="3" max="12" activeColor="#2f5d50" @change="onGenCount" />
      </view>
      <view class="btn primary block" :class="{ disabled: generating || !currentScene }" @tap="generate">{{ generating ? '生成中…' : '生成分镜' }}</view>
      <view class="muted mini mt8">为保证连贯性，将按所选场景替换该场景下的旧分镜。</view>
    </view>

    <view v-if="!shots.length" class="empty-box mt16">还没有分镜。选择场景后点击「生成分镜」。</view>

    <view v-for="s in shots" :key="s.id" class="card">
      <view class="row-between">
        <view class="row wrap gap8">
          <text class="card-title" style="margin: 0">{{ s.shot_no }}</text>
          <text class="chip accent">{{ s.shot_size }} · {{ s.camera_angle }}</text>
          <text class="chip">{{ s.movement }}</text>
          <text v-if="s.duration" class="chip">{{ s.duration }}s</text>
        </view>
        <view class="row gap8">
          <text class="btn sm plain" @tap="openEdit(s)">编辑</text>
          <text class="btn sm danger" @tap="remove(s)">删</text>
        </view>
      </view>
      <view class="small mt8">{{ s.description }}</view>
      <view v-if="s.dialogue" class="small kv mt8"><text class="k">对白</text>{{ s.dialogue }}</view>
      <view v-if="s.sfx" class="small kv"><text class="k">音效</text>{{ s.sfx }}</view>
      <view class="row wrap gap8 mt8">
        <text v-if="s.lens" class="chip">镜头 {{ s.lens }}</text>
        <text v-if="s.depth" class="chip">景深 {{ s.depth }}</text>
        <text v-if="s.lighting" class="chip">光线 {{ s.lighting }}</text>
        <text v-if="s.composition" class="chip">构图 {{ s.composition }}</text>
      </view>
      <view v-if="s.prompt_positive" class="mt8">
        <text class="chip green" @tap="copyText(s.prompt_positive)">复制正向提示词</text>
        <view class="small muted mt8" style="white-space: pre-wrap">{{ s.prompt_positive }}</view>
      </view>
      <view v-if="s.prompt_negative" class="mt8">
        <text class="chip warn" @tap="copyText(s.prompt_negative)">复制负向提示词</text>
        <view class="small muted mt8" style="white-space: pre-wrap">{{ s.prompt_negative }}</view>
      </view>
    </view>

    <SheetModal v-if="showSheet" title="编辑分镜" @close="showSheet = false">
      <view class="field"><text class="field-label">镜头号</text><input class="input" :maxlength="-1" v-model="form.shot_no" /></view>
      <view class="field"><text class="field-label">时长（秒）</text><input class="input" type="number" v-model="form.duration" /></view>
      <view class="field">
        <text class="field-label">景别</text>
        <picker :range="SHOT_SIZES" :value="sizeIndex" @change="onSize">
          <view class="input">{{ SHOT_SIZES[sizeIndex] }}</view>
        </picker>
      </view>
      <view class="field">
        <text class="field-label">机位角度</text>
        <picker :range="CAMERA_ANGLES" :value="angleIndex" @change="onAngle">
          <view class="input">{{ CAMERA_ANGLES[angleIndex] }}</view>
        </picker>
      </view>
      <view class="field">
        <text class="field-label">运镜</text>
        <picker :range="MOVEMENTS" :value="moveIndex" @change="onMove">
          <view class="input">{{ MOVEMENTS[moveIndex] }}</view>
        </picker>
      </view>
      <view class="field"><text class="field-label">镜头焦段</text><input class="input" :maxlength="-1" v-model="form.lens" /></view>
      <view class="field"><text class="field-label">景深</text><input class="input" :maxlength="-1" v-model="form.depth" /></view>
      <view class="field"><text class="field-label">光线</text><input class="input" :maxlength="-1" v-model="form.lighting" /></view>
      <view class="field"><text class="field-label">构图</text><input class="input" :maxlength="-1" v-model="form.composition" /></view>
      <view class="field"><text class="field-label">画面描述</text><textarea class="textarea" :maxlength="-1" v-model="form.description" /></view>
      <view class="field"><text class="field-label">对白</text><textarea class="textarea" :maxlength="-1" v-model="form.dialogue" /></view>
      <view class="field"><text class="field-label">音效</text><input class="input" :maxlength="-1" v-model="form.sfx" /></view>
      <view class="field"><text class="field-label">正向提示词</text><textarea class="textarea" :maxlength="-1" v-model="form.prompt_positive" /></view>
      <view class="field"><text class="field-label">负向提示词</text><textarea class="textarea" :maxlength="-1" v-model="form.prompt_negative" /></view>
      <view class="btn primary block" :class="{ disabled: busy }" @tap="save">{{ busy ? '保存中…' : '保存' }}</view>
    </SheetModal>
  </view>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { api, errorText, toast, confirmModal } from '@/api/http'
import { SHOT_SIZES, CAMERA_ANGLES, MOVEMENTS } from '@/api/constants'
import SheetModal from './SheetModal.vue'

const props = defineProps<{ projectId: number; focusSceneId?: number | null }>()
const emit = defineEmits(['changed'])

const scenes = ref<any[]>([])
const sceneIndex = ref(0)
const shots = ref<any[]>([])
const generating = ref(false)
const genInstruction = ref('')
const genCount = ref(6)
const showSheet = ref(false)
const editingId = ref<number | null>(null)
const busy = ref(false)
const sizeIndex = ref(0)
const angleIndex = ref(0)
const moveIndex = ref(0)

const form = reactive<any>({
  shot_no: '', duration: 3, shot_size: '中景', camera_angle: '平视', movement: '固定',
  lens: '', depth: '', lighting: '', composition: '', description: '', dialogue: '', sfx: '',
  prompt_positive: '', prompt_negative: '',
})

const sceneLabels = computed(() => scenes.value.map((s) => s.name))
const currentScene = computed(() => scenes.value[sceneIndex.value] || null)

function onGenCount(e: any) { genCount.value = Number(e.detail.value) }

async function loadScenes() {
  try {
    scenes.value = await api.get(`/api/projects/${props.projectId}/scenes`)
    if (props.focusSceneId) {
      const idx = scenes.value.findIndex((s) => s.id === props.focusSceneId)
      if (idx >= 0) sceneIndex.value = idx
    }
  } catch (e) {
    toast(errorText(e))
  }
}

async function loadShots() {
  try {
    shots.value = await api.get(`/api/projects/${props.projectId}/shots`)
  } catch (e) {
    toast(errorText(e))
  }
}

function onSceneChange(e: any) {
  sceneIndex.value = Number(e.detail.value)
}

async function generate() {
  if (generating.value || !currentScene.value) return
  generating.value = true
  try {
    const res: any = await api.post(`/api/projects/${props.projectId}/shots/generate`, {
      instruction: genInstruction.value, count: genCount.value, scene_id: currentScene.value.id,
    })
    toast(`已生成 ${res.shots?.length || 0} 个分镜`, 'success')
    await loadShots()
    emit('changed')
  } catch (e) {
    toast(errorText(e))
  } finally {
    generating.value = false
  }
}

function openEdit(s: any) {
  editingId.value = s.id
  Object.assign(form, {
    shot_no: s.shot_no || '', duration: s.duration || 0, shot_size: s.shot_size || '中景',
    camera_angle: s.camera_angle || '平视', movement: s.movement || '固定', lens: s.lens || '',
    depth: s.depth || '', lighting: s.lighting || '', composition: s.composition || '',
    description: s.description || '', dialogue: s.dialogue || '', sfx: s.sfx || '',
    prompt_positive: s.prompt_positive || '', prompt_negative: s.prompt_negative || '',
  })
  sizeIndex.value = Math.max(0, SHOT_SIZES.indexOf(form.shot_size))
  angleIndex.value = Math.max(0, CAMERA_ANGLES.indexOf(form.camera_angle))
  moveIndex.value = Math.max(0, MOVEMENTS.indexOf(form.movement))
  showSheet.value = true
}

function onSize(e: any) { sizeIndex.value = Number(e.detail.value); form.shot_size = SHOT_SIZES[sizeIndex.value] }
function onAngle(e: any) { angleIndex.value = Number(e.detail.value); form.camera_angle = CAMERA_ANGLES[angleIndex.value] }
function onMove(e: any) { moveIndex.value = Number(e.detail.value); form.movement = MOVEMENTS[moveIndex.value] }

async function save() {
  busy.value = true
  try {
    await api.patch(`/api/shots/${editingId.value}`, { ...form, duration: Number(form.duration) || 0 })
    showSheet.value = false
    toast('已保存', 'success')
    await loadShots()
    emit('changed')
  } catch (e) {
    toast(errorText(e))
  } finally {
    busy.value = false
  }
}

async function remove(s: any) {
  const ok = await confirmModal(`删除分镜「${s.shot_no}」？`)
  if (!ok) return
  try {
    await api.del(`/api/shots/${s.id}`)
    await loadShots()
    emit('changed')
  } catch (e) {
    toast(errorText(e))
  }
}

function copyText(text: string) {
  uni.setClipboardData({
    data: text,
    success: () => toast('已复制', 'success'),
  })
}

watch(() => props.focusSceneId, (id) => {
  if (id) {
    const idx = scenes.value.findIndex((s) => s.id === id)
    if (idx >= 0) sceneIndex.value = idx
  }
})

onMounted(async () => {
  await loadScenes()
  await loadShots()
})
</script>

<style scoped>
.kv { margin-bottom: 4rpx; }
.k { color: #8a8172; margin-right: 8rpx; }
</style>
