export const ART_STYLES = ['写实电影感', '日系动画', '国漫厚涂', '水墨写意', '赛博霓虹', '复古胶片']
export const GENRES = ['都市', '悬疑', '甜宠', '逆袭', '古装', '奇幻', '科幻', '家庭伦理', '职场', '喜剧']
export const FUNCTION_TAGS = ['开场钩子', '日常铺垫', '激励事件', '第一次转折', '中点', '危机', '高潮', '收束', '悬念钩子']
export const SCENE_ELEMENT_KEYS = ['空间尺度', '时间与天气', '光源', '材质与陈设', '声音', '气味与温度', '色彩基调', '可拍性提示']
export const RECONSTRUCT_MODES = [
  { value: 'structure_reuse', label: '结构复用' },
  { value: 'conflict_swap', label: '冲突替换' },
  { value: 'relation_reorder', label: '关系重排' },
]
export const RELATION_ROLES = ['主角', '对手', '盟友', '关键配角', '次要人物', '线索人物', '旁观者', '引路人']
export const SHOT_SIZES = ['远景', '全景', '中景', '近景', '特写', '大特写']
export const CAMERA_ANGLES = ['平视', '俯拍', '仰拍', '过肩', '主观视角']
export const MOVEMENTS = ['固定', '缓推', '缓拉', '横摇', '跟移', '升降']
export const MATERIAL_STATUS: Record<string, string> = {
  pending: '待拆解',
  decomposed: '已拆解',
}
