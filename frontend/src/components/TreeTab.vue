<template>
  <view>
    <view class="row-between mb16">
      <text class="muted small">共 {{ totalBeats }} 个事件点 · {{ chapters.length }} 章</text>
      <view class="btn sm" @tap="openNew">＋ 手动添加事件点</view>
    </view>

    <view v-if="!groups.length" class="empty-box">还没有章节，先去「素材」页导入素材并做结构拆解。</view>

    <view v-for="g in groups" :key="g.key" class="card">
      <view class="card-title">
        <text>{{ g.title }}</text>
        <view class="row gap8">
          <text v-if="g.time_span" class="chip">{{ g.time_span }}</text>
          <text v-if="g.content" class="chip accent" @tap="toggleChapter(g.key)">{{ openChapters[g.key] ? '收起正文' : '查看正文' }}</text>
        </view>
      </view>
      <view v-if="g.summary" class="small muted mb8">{{ g.summary }}</view>
      <view v-if="g.main_event" class="small mb8">主要事件：{{ g.main_event }}</view>
      <view v-if="openChapters[g.key]" class="textarea small" style="max-height: 320rpx; overflow-y: auto; white-space: pre-wrap" :maxlength="-1">{{ g.content }}</view>
      <view class="divider" />
      <view v-if="!g.beats.length" class="muted small">本章暂无事件点</view>
      <view v-for="b in g.beats" :key="b.id" class="beat">
        <view class="row-between">
          <view class="row wrap gap8">
            <text class="chip green">{{ b.function_tag }}</text>
            <text class="chip">{{ sourceLabel(b.source_type) }}</text>
            <text v-if="b.status === 'needs_recalc'" class="chip warn">待重算</text>
            <text v-if="b.status === 'archived'" class="chip warn">已归档</text>
            <text v-if="b.score" class="chip accent">{{ b.score }}分</text>
          </view>
          <view class="row gap8">
            <text class="btn sm plain" @tap="openEdit(b)">编辑</text>
            <text v-if="b.status !== 'archived'" class="btn sm plain" @tap="revert(b)">回退</text>
            <text class="btn sm danger" @tap="remove(b)">删</text>
          </view>
        </view>
        <view class="beat-title">{{ b.title }}</view>
        <view class="small kv"><text class="k">触发事件</text>{{ b.trigger_event }}</view>
        <view v-if="b.conflict_escalation" class="small kv"><text class="k">冲突升级</text>{{ b.conflict_escalation }}</view>
        <view v-if="b.motivation" class="small kv"><text class="k">人物动机</text>{{ b.motivation }}</view>
        <view v-if="b.cost" class="small kv"><text class="k">代价</text>{{ b.cost }}</view>
        <view v-if="b.impact" class="small kv"><text class="k">后续影响</text>{{ b.impact }}</view>
        <view v-if="b.payoff" class="small kv"><text class="k">伏笔动作</text>{{ b.payoff }}</view>
        <view v-if="b.risk" class="small kv muted"><text class="k">风险</text>{{ b.risk }}</view>
        <view v-if="b.body" class="row mt8">
          <text class="btn sm plain" @tap="toggleBody(b.id)">{{ openBodies[b.id] ? '收起正文' : `查看正文 · ${b.body.length} 字` }}</text>
        </view>
        <view v-if="b.body && openBodies[b.id]" class="body-preview">{{ b.body }}</view>
      </view>
    </view>

    <SheetModal v-if="showSheet" :title="editingId ? '编辑事件点' : '新增事件点'" @close="showSheet = false">
      <view class="field">
        <text class="field-label">功能位（桥段标签）</text>
        <picker :range="FUNCTION_TAGS" :value="formTagIndex" @change="onTagChange">
          <view class="input">{{ form.function_tag }}</view>
        </picker>
      </view>
      <view class="field">
        <text class="field-label">所属章节</text>
        <picker :range="chapterOptions" :value="chapterIndex" @change="onChapterChange">
          <view class="input">{{ chapterOptions[chapterIndex] }}</view>
        </picker>
      </view>
      <view class="field">
        <text class="field-label">事件点标题</text>
        <input class="input" :maxlength="-1" v-model="form.title" placeholder="一句话说清这个事件" />
      </view>
      <view class="field">
        <text class="field-label">触发事件</text>
        <textarea class="textarea" :maxlength="-1" v-model="form.trigger_event" placeholder="可拍可演的具体事件" />
      </view>
      <view class="field">
        <text class="field-label">冲突升级方式</text>
        <textarea class="textarea" :maxlength="-1" v-model="form.conflict_escalation" />
      </view>
      <view class="field">
        <text class="field-label">人物动机</text>
        <textarea class="textarea" :maxlength="-1" v-model="form.motivation" />
      </view>
      <view class="field">
        <text class="field-label">代价（谁失去什么）</text>
        <textarea class="textarea" :maxlength="-1" v-model="form.cost" />
      </view>
      <view class="field">
        <text class="field-label">后续影响</text>
        <textarea class="textarea" :maxlength="-1" v-model="form.impact" />
      </view>
      <view class="field">
        <text class="field-label">伏笔动作</text>
        <textarea class="textarea" :maxlength="-1" v-model="form.payoff" />
      </view>
      <view class="field">
        <text class="field-label">推荐分（0-100）</text>
        <input class="input" type="number" v-model="form.score" />
      </view>
      <view class="field">
        <text class="field-label">风险提示</text>
        <textarea class="textarea" :maxlength="-1" v-model="form.risk" />
      </view>
      <view class="btn primary block" :class="{ disabled: busy }" @tap="save">{{ busy ? '保存中…' : '保存' }}</view>
    </SheetModal>
  </view>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { api, errorText, toast, confirmModal } from '@/api/http'
import { FUNCTION_TAGS } from '@/api/constants'
import SheetModal from './SheetModal.vue'

const props = defineProps<{ projectId: number }>()
const emit = defineEmits(['changed'])

const chapters = ref<any[]>([])
const unassigned = ref<any[]>([])
const openChapters = reactive<Record<string, boolean>>({})
const openBodies = reactive<Record<number, boolean>>({})
const showSheet = ref(false)
const editingId = ref<number | null>(null)
const busy = ref(false)
const chapterOptions = computed(() => ['不指定章节', ...chapters.value.map((c, i) => `${i + 1}. ${c.title}`)])
const chapterIndex = ref(0)

const emptyForm = () => ({
  chapter_id: null as number | null,
  function_tag: '日常铺垫',
  title: '',
  trigger_event: '',
  conflict_escalation: '',
  motivation: '',
  cost: '',
  impact: '',
  payoff: '',
  score: 0,
  risk: '',
})
const form = reactive<any>(emptyForm())
const formTagIndex = computed(() => {
  const i = FUNCTION_TAGS.indexOf(form.function_tag)
  return i < 0 ? 0 : i
})

const totalBeats = computed(() => chapters.value.reduce((sum, c) => sum + (c.beats?.length || 0), 0) + unassigned.value.length)

const groups = computed(() => {
  const list = chapters.value.map((c) => ({
    key: String(c.id), id: c.id, title: c.title, summary: c.summary, main_event: c.main_event,
    content: c.content, time_span: c.time_span, beats: c.beats || [],
  }))
  if (unassigned.value.length) {
    list.push({ key: 'unassigned', id: null as any, title: '未分章事件点', summary: '', main_event: '', content: '', time_span: '', beats: unassigned.value })
  }
  return list
})

function sourceLabel(s: string) {
  if (s === 'prediction') return '推演'
  if (s === 'manual') return '手写'
  return '拆解'
}

async function load() {
  try {
    const tree = await api.get(`/api/projects/${props.projectId}/tree`)
    chapters.value = tree.chapters || []
    unassigned.value = tree.unassigned_beats || []
  } catch (e) {
    toast(errorText(e))
  }
}

function toggleChapter(key: string) {
  openChapters[key] = !openChapters[key]
}
function toggleBody(id: number) {
  openBodies[id] = !openBodies[id]
}

function openNew() {
  editingId.value = null
  Object.assign(form, emptyForm())
  chapterIndex.value = 0
  showSheet.value = true
}

function openEdit(b: any) {
  editingId.value = b.id
  Object.assign(form, {
    chapter_id: b.chapter_id ?? null, function_tag: b.function_tag || '日常铺垫', title: b.title || '',
    trigger_event: b.trigger_event || '', conflict_escalation: b.conflict_escalation || '',
    motivation: b.motivation || '', cost: b.cost || '', impact: b.impact || '', payoff: b.payoff || '',
    score: b.score || 0, risk: b.risk || '',
  })
  const idx = chapters.value.findIndex((c) => c.id === b.chapter_id)
  chapterIndex.value = idx < 0 ? 0 : idx + 1
  showSheet.value = true
}

function onTagChange(e: any) {
  form.function_tag = FUNCTION_TAGS[Number(e.detail.value)] || FUNCTION_TAGS[0]
}
function onChapterChange(e: any) {
  const i = Number(e.detail.value)
  chapterIndex.value = i
  const idx = i - 1
  form.chapter_id = idx >= 0 && chapters.value[idx] ? chapters.value[idx].id : null
}

async function save() {
  if (!form.title.trim()) {
    toast('请填写事件点标题')
    return
  }
  busy.value = true
  try {
    const payload = { ...form, score: Number(form.score) || 0 }
    if (editingId.value) {
      await api.patch(`/api/beats/${editingId.value}`, payload)
    } else {
      await api.post(`/api/projects/${props.projectId}/beats`, payload)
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

async function revert(b: any) {
  const ok = await confirmModal(`回退并归档「${b.title}」？后续由该事件推演出的节点会标记为待重新计算。`)
  if (!ok) return
  try {
    await api.post(`/api/beats/${b.id}/revert`)
    toast('已回退')
    await load()
    emit('changed')
  } catch (e) {
    toast(errorText(e))
  }
}

async function remove(b: any) {
  const ok = await confirmModal(`删除事件点「${b.title}」？`)
  if (!ok) return
  try {
    await api.del(`/api/beats/${b.id}`)
    await load()
    emit('changed')
  } catch (e) {
    toast(errorText(e))
  }
}

onMounted(load)
</script>

<style scoped>
.beat {
  border: 2rpx solid #ece6da;
  border-radius: 14rpx;
  padding: 18rpx;
  margin-bottom: 16rpx;
  background: #fffefb;
}
.beat-title { font-size: 28rpx; font-weight: 700; margin: 10rpx 0 6rpx; }
.kv { margin-bottom: 4rpx; }
.k { color: #8a8172; margin-right: 8rpx; }
.body-preview {
  margin-top: 10rpx;
  padding: 14rpx;
  border-radius: 10rpx;
  background: #fff;
  border: 2rpx solid #e3efe9;
  white-space: pre-wrap;
  line-height: 1.8;
  font-size: 26rpx;
  color: #2c3a34;
}
</style>
