<template>
  <view>
    <view class="card">
      <view class="card-title">生成新走向</view>
      <view class="field">
        <text class="field-label">当前核心冲突</text>
        <input class="input" :maxlength="-1" v-model="form.core_conflict" placeholder="不填则使用项目简介" />
      </view>
      <view class="field">
        <text class="field-label">限定条件</text>
        <textarea class="textarea" :maxlength="-1" v-model="form.constraints" placeholder="例如：不要超自然解释；本集必须收束" />
      </view>
      <view class="field">
        <text class="field-label">补充上下文</text>
        <textarea class="textarea" :maxlength="-1" v-model="form.extra_context" placeholder="人物当前状态、可用场景、必须保留的线索等" />
      </view>
      <view class="field">
        <text class="field-label">新颖度：{{ form.novelty }}</text>
        <slider :value="form.novelty" min="0" max="100" activeColor="#2f5d50" @change="onNovelty" />
      </view>
      <view class="field">
        <text class="field-label">候选数量：{{ form.count }}</text>
        <slider :value="form.count" min="1" max="6" activeColor="#2f5d50" @change="onCount" />
      </view>
      <view class="btn primary block" :class="{ disabled: busy }" @tap="run">{{ busy ? '推演中…' : '推演走向' }}</view>
      <view class="muted mini mt8">推演结果不会自动进入剧本树，选定后才锁定为事件点。</view>
    </view>

    <view v-if="predictions.length" class="card-title mt16">推演记录</view>
    <view v-for="p in predictions" :key="p.id" class="card">
      <view class="row-between">
        <text class="small muted">#{{ p.id }} · {{ formatTime(p.created_at) }}</text>
        <view class="row gap8">
          <text class="chip" :class="p.engine === 'llm' ? 'green' : ''">{{ p.engine === 'llm' ? '大模型' : '本地规则' }}</text>
          <text class="chip">新颖度 {{ p.novelty }}</text>
        </view>
      </view>
      <view v-if="p.core_conflict" class="small mt8">核心冲突：{{ p.core_conflict }}</view>
      <view v-if="p.constraints" class="small muted">限定：{{ p.constraints }}</view>
      <view class="divider" />
      <view v-for="(c, idx) in p.candidates" :key="idx" class="cand" :class="{ chosen: p.chosen_index === idx }">
        <view class="row-between">
          <text class="cand-title">{{ c.title }}</text>
          <text class="chip accent">{{ c.score ?? 0 }}分</text>
        </view>
        <view class="small kv"><text class="k">触发事件</text>{{ c.trigger_event }}</view>
        <view v-if="c.conflict_escalation" class="small kv"><text class="k">冲突升级</text>{{ c.conflict_escalation }}</view>
        <view v-if="c.motivation" class="small kv"><text class="k">人物动机</text>{{ c.motivation }}</view>
        <view v-if="c.cost" class="small kv"><text class="k">代价</text>{{ c.cost }}</view>
        <view v-if="c.impact" class="small kv"><text class="k">后续影响</text>{{ c.impact }}</view>
        <view v-if="c.payoff" class="small kv"><text class="k">伏笔动作</text>{{ c.payoff }}</view>
        <view v-if="c.risk" class="small kv muted"><text class="k">风险</text>{{ c.risk }}</view>
        <view class="row mt8 wrap gap8">
          <text v-if="p.chosen_index === idx" class="chip green">已选定</text>
          <text v-else-if="p.chosen_index !== null && p.chosen_index !== undefined" class="chip">未选中</text>
          <text v-else class="btn sm primary" :class="{ disabled: choosing === p.id }" @tap="choose(p, idx)">选择并锁定为事件点</text>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { api, errorText, toast } from '@/api/http'

const props = defineProps<{ projectId: number; defaultNovelty?: number }>()
const emit = defineEmits(['changed'])

const predictions = ref<any[]>([])
const busy = ref(false)
const choosing = ref<number | null>(null)
const form = reactive({
  core_conflict: '',
  constraints: '',
  extra_context: '',
  novelty: props.defaultNovelty ?? 50,
  count: 3,
})

function formatTime(iso: string) {
  return iso ? iso.replace('T', ' ').slice(0, 16) : ''
}
function onNovelty(e: any) { form.novelty = Number(e.detail.value) }
function onCount(e: any) { form.count = Number(e.detail.value) }

async function load() {
  try {
    predictions.value = await api.get(`/api/projects/${props.projectId}/predictions`)
  } catch (e) {
    toast(errorText(e))
  }
}

async function run() {
  if (busy.value) return
  busy.value = true
  try {
    const created = await api.post(`/api/projects/${props.projectId}/predictions`, { ...form })
    predictions.value.unshift(created)
    toast(`已生成 ${created.candidates?.length || 0} 条走向`, 'success')
    emit('changed')
  } catch (e) {
    toast(errorText(e))
  } finally {
    busy.value = false
  }
}

async function choose(p: any, idx: number) {
  choosing.value = p.id
  try {
    await api.post(`/api/predictions/${p.id}/choose`, { candidate_index: idx })
    p.chosen_index = idx
    toast('已锁定为事件点', 'success')
    emit('changed')
  } catch (e) {
    toast(errorText(e))
  } finally {
    choosing.value = null
  }
}

onMounted(load)
</script>

<style scoped>
.cand {
  border: 2rpx solid #ece6da;
  border-radius: 14rpx;
  padding: 18rpx;
  margin-bottom: 16rpx;
  background: #fffefb;
}
.cand.chosen { border-color: #2f5d50; background: #f2f8f5; }
.cand-title { font-size: 28rpx; font-weight: 700; }
.kv { margin-bottom: 4rpx; }
.k { color: #8a8172; margin-right: 8rpx; }
</style>
