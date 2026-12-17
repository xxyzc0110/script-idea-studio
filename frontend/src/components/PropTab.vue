<template>
  <view>
    <view class="card">
      <view class="card-title">生成道具</view>
      <view class="field">
        <text class="field-label">补充要求（可选）</text>
        <textarea class="textarea" :maxlength="-1" v-model="genInstruction" placeholder="例如：一个和旧案有关的物件" />
      </view>
      <view class="field">
        <text class="field-label">数量：{{ genCount }}</text>
        <slider :value="genCount" min="1" max="5" activeColor="#2f5d50" @change="onGenCount" />
      </view>
      <view class="row wrap gap8">
        <view class="btn primary" :class="{ disabled: generating }" @tap="generate">{{ generating ? '生成中…' : '生成道具' }}</view>
        <view class="btn plain" @tap="openNew">＋ 手动添加</view>
      </view>
    </view>

    <view v-if="!props.length" class="empty-box mt16">还没有道具卡。可以从素材拆解得到，也可以手动添加或生成。</view>

    <view v-for="p in props" :key="p.id" class="card">
      <view class="row-between">
        <view class="row wrap gap8">
          <text class="card-title" style="margin: 0">{{ p.name }}</text>
          <text class="chip accent">{{ p.narrative_role }}</text>
        </view>
        <view class="row gap8">
          <text class="btn sm plain" @tap="openEdit(p)">编辑</text>
          <text class="btn sm danger" @tap="remove(p)">删</text>
        </view>
      </view>
      <view v-if="p.alias" class="small muted mt8">别名：{{ p.alias }}</view>
      <view class="divider" />
      <view v-if="p.appearance" class="small kv"><text class="k">外观</text>{{ p.appearance }}</view>
      <view v-if="p.material_size" class="small kv"><text class="k">材质尺度</text>{{ p.material_size }}</view>
      <view v-if="p.function" class="small kv"><text class="k">功能用途</text>{{ p.function }}</view>
      <view v-if="p.first_appearance" class="small kv"><text class="k">首次出场</text>{{ p.first_appearance }}</view>
      <view v-if="p.related_characters && p.related_characters.length" class="small kv"><text class="k">关联人物</text>{{ (p.related_characters || []).join('、') }}</view>
      <view v-if="p.state_sequence && p.state_sequence.length" class="mt8">
        <text class="chip">状态变化</text>
        <view v-for="(s, i) in p.state_sequence" :key="i" class="small mt8">{{ i + 1 }}. {{ s.state || s }}</view>
      </view>
    </view>

    <SheetModal v-if="showSheet" :title="editingId ? '编辑道具' : '新增道具'" @close="showSheet = false">
      <view class="field"><text class="field-label">名称</text><input class="input" :maxlength="-1" v-model="form.name" /></view>
      <view class="field"><text class="field-label">别名</text><input class="input" :maxlength="-1" v-model="form.alias" /></view>
      <view class="field"><text class="field-label">外观</text><textarea class="textarea" :maxlength="-1" v-model="form.appearance" /></view>
      <view class="field"><text class="field-label">材质尺度</text><textarea class="textarea" :maxlength="-1" v-model="form.material_size" /></view>
      <view class="field"><text class="field-label">功能用途</text><textarea class="textarea" :maxlength="-1" v-model="form.function" /></view>
      <view class="field">
        <text class="field-label">叙事角色</text>
        <picker :range="NARRATIVE_ROLES" :value="roleIndex" @change="onRoleChange">
          <view class="input">{{ NARRATIVE_ROLES[roleIndex] }}</view>
        </picker>
      </view>
      <view class="field"><text class="field-label">首次出场</text><input class="input" :maxlength="-1" v-model="form.first_appearance" /></view>
      <view class="field">
        <text class="field-label">状态变化（JSON 数组，可选）</text>
        <textarea class="textarea" :maxlength="-1" v-model="form.stateText" placeholder='[{"stage":"开场","state":"完好"}]' />
      </view>
      <view class="field">
        <text class="field-label">关联人物（逗号分隔）</text>
        <input class="input" :maxlength="-1" v-model="form.related" placeholder="沈砚, 顾晚" />
      </view>
      <view class="btn primary block" :class="{ disabled: busy }" @tap="save">{{ busy ? '保存中…' : '保存' }}</view>
    </SheetModal>
  </view>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { api, errorText, toast, confirmModal } from '@/api/http'
import SheetModal from './SheetModal.vue'

const NARRATIVE_ROLES = ['线索', '信物', '武器', '干扰项', '环境道具', '其他']

const props = defineProps<{ projectId: number }>()
const emit = defineEmits(['changed'])

const propsList = ref<any[]>([])
const generating = ref(false)
const genInstruction = ref('')
const genCount = ref(2)
const showSheet = ref(false)
const editingId = ref<number | null>(null)
const busy = ref(false)
const roleIndex = ref(0)

const emptyForm = () => ({
  name: '', alias: '', appearance: '', material_size: '', function: '',
  narrative_role: '线索', first_appearance: '', stateText: '', related: '',
})
const form = reactive<any>(emptyForm())

function onGenCount(e: any) { genCount.value = Number(e.detail.value) }

async function load() {
  try {
    propsList.value = await api.get(`/api/projects/${props.projectId}/props`)
  } catch (e) {
    toast(errorText(e))
  }
}

async function generate() {
  if (generating.value) return
  generating.value = true
  try {
    const res: any = await api.post(`/api/projects/${props.projectId}/props/generate`, {
      instruction: genInstruction.value, count: genCount.value,
    })
    toast(`新增 ${res.created?.length || 0} 个道具`, 'success')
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
  Object.assign(form, emptyForm())
  roleIndex.value = 0
  showSheet.value = true
}

function openEdit(p: any) {
  editingId.value = p.id
  Object.assign(form, {
    name: p.name || '', alias: p.alias || '', appearance: p.appearance || '',
    material_size: p.material_size || '', function: p.function || '',
    narrative_role: p.narrative_role || '线索', first_appearance: p.first_appearance || '',
    stateText: p.state_sequence && p.state_sequence.length ? JSON.stringify(p.state_sequence, null, 2) : '',
    related: (p.related_characters || []).join(', '),
  })
  const idx = NARRATIVE_ROLES.indexOf(form.narrative_role)
  roleIndex.value = idx < 0 ? 0 : idx
  showSheet.value = true
}

function onRoleChange(e: any) {
  roleIndex.value = Number(e.detail.value)
  form.narrative_role = NARRATIVE_ROLES[roleIndex.value] || '其他'
}

async function save() {
  if (!form.name.trim()) {
    toast('请填写道具名称')
    return
  }
  let state_sequence: any = []
  if (form.stateText.trim()) {
    try { state_sequence = JSON.parse(form.stateText) } catch { toast('状态变化 JSON 格式有误'); return }
  }
  busy.value = true
  try {
    const payload = {
      name: form.name.trim(), alias: form.alias, appearance: form.appearance,
      material_size: form.material_size, function: form.function,
      narrative_role: form.narrative_role, first_appearance: form.first_appearance,
      state_sequence,
      related_characters: String(form.related).split(/[,，、]/).map((t) => t.trim()).filter(Boolean),
    }
    if (editingId.value) {
      await api.patch(`/api/props/${editingId.value}`, payload)
    } else {
      await api.post(`/api/projects/${props.projectId}/props`, payload)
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

async function remove(p: any) {
  const ok = await confirmModal(`删除道具「${p.name}」？`)
  if (!ok) return
  try {
    await api.del(`/api/props/${p.id}`)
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
