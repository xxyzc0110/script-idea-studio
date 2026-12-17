const BASE: string = ((import.meta as any).env?.VITE_API_BASE as string) || ''

export const API_BASE = BASE

function request<T = any>(method: string, path: string, data?: any): Promise<T> {
  return new Promise((resolve, reject) => {
    uni.request({
      url: BASE + path,
      method: method as any,
      data,
      timeout: 120000,
      header: { 'Content-Type': 'application/json' },
      success: (res: any) => {
        if (res.statusCode >= 200 && res.statusCode < 300) {
          resolve(res.data as T)
        } else {
          let detail = `请求失败 (${res.statusCode})`
          if (res.data) {
            const raw = res.data.detail || res.data.message
            if (typeof raw === 'string') detail = raw
            else if (raw) detail = JSON.stringify(raw)
          }
          reject(new Error(detail))
        }
      },
      fail: (err: any) => reject(new Error(err?.errMsg || '网络请求失败')),
    })
  })
}

export const api = {
  get: <T = any>(path: string, data?: any) => request<T>('GET', path, data),
  post: <T = any>(path: string, data?: any) => request<T>('POST', path, data),
  patch: <T = any>(path: string, data?: any) => request<T>('PATCH', path, data),
  del: <T = any>(path: string) => request<T>('DELETE', path),
}

export function toast(title: string, icon: 'none' | 'success' | 'error' = 'none') {
  uni.showToast({ title: String(title).slice(0, 60), icon })
}

export function errorText(err: any): string {
  return err?.message || String(err || '操作失败')
}

export function confirmModal(content: string, title = '请确认'): Promise<boolean> {
  return new Promise((resolve) => {
    uni.showModal({
      title,
      content,
      success: (r: any) => resolve(!!r.confirm),
      fail: () => resolve(false),
    })
  })
}
