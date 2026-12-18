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
        <text class="field-label">组名称</text>
        <input class="input" :maxlength="-1" v-model="form.name" :placeholder="kind === 'scene' ? '例如：雨夜医院走廊' : '例如：30岁女医生'" />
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
      <view class="btn primary block mt16" :class="{ disabled: busy }" @tap="save">{{ busy ? '保存中…' : '保存' }}</view>
    </SheetModal>
  </view>
</template>

<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { api, confirmModal, errorText, toast } from '@/api/http'
import SheetModal from '@/components/SheetModal.vue'

const kind = ref<'scene' | 'character'>('scene')
const groups = ref<any[]>([])
const loading = ref(true)
const busy = ref(false)
const showAdd = ref(false)
const expandedId = ref<number | null>(null)
const builtin = reactive({ scenes: 0, characters: 0 })
const form = reactive({ name: '', summary: '', prompt: '', pair_desc: '', negative: '' })

const kindLabel = computed(() => (kind.value === 'scene' ? '场景' : '人物'))

function resetForm() {
  form.name = ''
  form.summary = ''
  form.prompt = ''
  form.pair_desc = ''
  form.negative = ''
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
  if (busy.value) return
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
</style>
