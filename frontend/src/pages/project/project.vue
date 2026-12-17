<template>
  <view class="page project-page">
    <view v-if="!project" class="empty-box mt16">{{ loading ? '加载中…' : '项目不存在或已删除' }}</view>

    <template v-else>
      <view class="card summary">
        <view class="row-between">
          <text class="proj-title">{{ project.title }}</text>
          <view class="row gap8">
            <text class="chip accent">{{ project.genre }}</text>
            <text class="btn sm plain" @tap="openEdit">编辑</text>
          </view>
        </view>
        <view class="row wrap gap8 mt8">
          <text class="chip">{{ project.episode_count }} 集</text>
          <text class="chip">每集 {{ project.episode_minutes }} 分钟</text>
          <text class="chip">{{ project.art_style }}</text>
          <text class="chip">新颖度 {{ project.novelty }}</text>
        </view>
        <view v-if="project.synopsis" class="small muted mt8">{{ project.synopsis }}</view>
        <view v-if="project.counts" class="row wrap gap8 mt8">
          <text class="chip">章节 {{ project.counts.chapters }}</text>
          <text class="chip">事件点 {{ project.counts.beats }}</text>
          <text class="chip">人物 {{ project.counts.characters }}</text>
          <text class="chip">场景 {{ project.counts.scenes }}</text>
          <text class="chip">道具 {{ project.counts.props }}</text>
          <text class="chip">分镜 {{ project.counts.shots }}</text>
        </view>
      </view>

      <scroll-view scroll-x class="tabs" :show-scrollbar="false">
        <view class="tabs-inner">
          <view v-for="t in TABS" :key="t.key" class="tab" :class="{ active: tab === t.key }" @tap="tab = t.key">
            {{ t.label }}
          </view>
        </view>
      </scroll-view>

      <view class="mt16">
        <TreeTab v-if="tab === 'tree'" :project-id="projectId" @changed="loadProject" />
        <PredictTab v-else-if="tab === 'predict'" :project-id="projectId" :default-novelty="project.novelty" @changed="loadProject" />
        <MaterialTab v-else-if="tab === 'material'" :project-id="projectId" @changed="loadProject" />
        <CharacterTab v-else-if="tab === 'character'" :project-id="projectId" @changed="loadProject" />
        <SceneTab v-else-if="tab === 'scene'" :project-id="projectId" @changed="loadProject" @go-shots="goShots" />
        <PropTab v-else-if="tab === 'prop'" :project-id="projectId" @changed="loadProject" />
        <ShotTab v-else-if="tab === 'shot'" :project-id="projectId" :focus-scene-id="shotFocusSceneId" @changed="loadProject" />
        <ExportTab v-else-if="tab === 'export'" :project-id="projectId" :project-title="project.title" />
      </view>
    </template>

    <SheetModal v-if="showEdit" title="编辑项目" @close="showEdit = false">
      <view class="field">
        <text class="field-label">项目名称</text>
        <input class="input" :maxlength="-1" v-model="editForm.title" />
      </view>
      <view class="field">
        <text class="field-label">故事类型</text>
        <picker :range="GENRES" :value="editGenreIndex" @change="onEditGenre">
          <view class="input">{{ GENRES[editGenreIndex] }}</view>
        </picker>
      </view>
      <view class="row gap8">
        <view class="field" style="flex: 1">
          <text class="field-label">集数</text>
          <input class="input" type="number" v-model="editForm.episode_count" />
        </view>
        <view class="field" style="flex: 1">
          <text class="field-label">每集分钟数</text>
          <input class="input" type="number" v-model="editForm.episode_minutes" />
        </view>
      </view>
      <view class="field">
        <text class="field-label">画风</text>
        <picker :range="ART_STYLES" :value="editStyleIndex" @change="onEditStyle">
          <view class="input">{{ ART_STYLES[editStyleIndex] }}</view>
        </picker>
      </view>
      <view class="field">
        <text class="field-label">故事简介</text>
        <textarea class="textarea" :maxlength="-1" v-model="editForm.synopsis" />
      </view>
      <view class="field">
        <text class="field-label">新颖度：{{ editForm.novelty }}</text>
        <slider :value="editForm.novelty" min="0" max="100" activeColor="#2f5d50" @change="onEditNovelty" />
      </view>
      <view class="btn primary block" :class="{ disabled: editBusy }" @tap="saveEdit">{{ editBusy ? '保存中…' : '保存' }}</view>
    </SheetModal>
  </view>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { onLoad, onShow } from '@dcloudio/uni-app'
import { api, errorText, toast } from '@/api/http'
import { ART_STYLES, GENRES } from '@/api/constants'
import SheetModal from '@/components/SheetModal.vue'
import TreeTab from '@/components/TreeTab.vue'
import PredictTab from '@/components/PredictTab.vue'
import MaterialTab from '@/components/MaterialTab.vue'
import CharacterTab from '@/components/CharacterTab.vue'
import SceneTab from '@/components/SceneTab.vue'
import PropTab from '@/components/PropTab.vue'
import ShotTab from '@/components/ShotTab.vue'
import ExportTab from '@/components/ExportTab.vue'

const TABS = [
  { key: 'tree', label: '剧本树' },
  { key: 'predict', label: '走向推演' },
  { key: 'material', label: '素材' },
  { key: 'character', label: '人物' },
  { key: 'scene', label: '场景' },
  { key: 'prop', label: '道具' },
  { key: 'shot', label: '分镜' },
  { key: 'export', label: '导出' },
]

const projectId = ref(0)
const project = ref<any>(null)
const loading = ref(false)
const tab = ref('tree')
const shotFocusSceneId = ref<number | null>(null)
const loadedOnce = ref(false)

const showEdit = ref(false)
const editBusy = ref(false)
const editGenreIndex = ref(0)
const editStyleIndex = ref(0)
const editForm = ref<any>({
  title: '', episode_count: '1', episode_minutes: '3', synopsis: '', novelty: 50,
})

async function loadProject() {
  if (!projectId.value) return
  try {
    project.value = await api.get(`/api/projects/${projectId.value}`)
  } catch (e) {
    toast(errorText(e))
  }
}

function openEdit() {
  if (!project.value) return
  editForm.value = {
    title: project.value.title, episode_count: String(project.value.episode_count),
    episode_minutes: String(project.value.episode_minutes), synopsis: project.value.synopsis || '',
    novelty: project.value.novelty ?? 50,
  }
  editGenreIndex.value = Math.max(0, GENRES.indexOf(project.value.genre))
  editStyleIndex.value = Math.max(0, ART_STYLES.indexOf(project.value.art_style))
  showEdit.value = true
}

function onEditGenre(e: any) { editGenreIndex.value = Number(e.detail.value) }
function onEditStyle(e: any) { editStyleIndex.value = Number(e.detail.value) }
function onEditNovelty(e: any) { editForm.value.novelty = Number(e.detail.value) }

async function saveEdit() {
  if (!editForm.value.title.trim()) {
    toast('请填写项目名称')
    return
  }
  editBusy.value = true
  try {
    await api.patch(`/api/projects/${projectId.value}`, {
      title: editForm.value.title.trim(),
      genre: GENRES[editGenreIndex.value],
      episode_count: Math.max(1, Number(editForm.value.episode_count) || 1),
      episode_minutes: Math.max(1, Number(editForm.value.episode_minutes) || 3),
      art_style: ART_STYLES[editStyleIndex.value],
      synopsis: editForm.value.synopsis,
      novelty: editForm.value.novelty,
    })
    showEdit.value = false
    toast('已保存', 'success')
    await loadProject()
  } catch (e) {
    toast(errorText(e))
  } finally {
    editBusy.value = false
  }
}

function goShots(sceneId: number) {
  shotFocusSceneId.value = sceneId
  tab.value = 'shot'
}

onLoad((options: any) => {
  projectId.value = Number(options?.id || 0)
  loading.value = true
  loadProject().finally(() => { loading.value = false; loadedOnce.value = true })
})

onShow(() => {
  if (loadedOnce.value) loadProject()
})
</script>

<style scoped>
.project-page { padding-bottom: 120rpx; }
.proj-title { font-size: 34rpx; font-weight: 800; }
.tabs { margin-top: 20rpx; white-space: nowrap; }
.tabs-inner { display: inline-flex; gap: 12rpx; padding-bottom: 6rpx; }
.tab {
  display: inline-flex;
  align-items: center;
  height: 60rpx;
  padding: 0 26rpx;
  border-radius: 30rpx;
  background: #fff;
  border: 2rpx solid #e3ddd0;
  font-size: 26rpx;
  color: #5a5346;
  flex-shrink: 0;
}
.tab.active { background: #2f5d50; color: #fff; border-color: #2f5d50; }
</style>
