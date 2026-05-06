import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api } from '@/app/lib/api'

export const useAiStore = defineStore('ai', () => {
  const chats = ref([])
  const activeChatId = ref(null)
  const chatsLoading = ref(false)
  const chatsLoaded = ref(false)
  const chatsHasMore = ref(false)
  const _chatsPage = ref(1)
  const _deletingId = ref(null)

  async function fetchChats() {
    _chatsPage.value = 1
    chatsLoading.value = true
    try {
      const data = await api.get('/ai/chats/?page_size=30')
      chats.value = Array.isArray(data) ? data : (data.results ?? [])
      chatsHasMore.value = !Array.isArray(data) && !!data.next
      chatsLoaded.value = true
    } finally {
      chatsLoading.value = false
    }
  }

  async function fetchMoreChats() {
    if (!chatsHasMore.value || chatsLoading.value) return
    chatsLoading.value = true
    try {
      _chatsPage.value++
      const data = await api.get(`/ai/chats/?page_size=30&page=${_chatsPage.value}`)
      chats.value.push(...(data.results ?? []))
      chatsHasMore.value = !!data.next
    } finally {
      chatsLoading.value = false
    }
  }

  async function createChat() {
    const chat = await api.post('/ai/chats/', {})
    chats.value.unshift(chat)
    return chat
  }

  async function loadChat(id) {
    return await api.get(`/ai/chats/${id}/`)
  }

  async function removeChat(id) {
    await api.delete(`/ai/chats/${id}/`)
    chats.value = chats.value.filter((c) => c.id !== id)
    if (activeChatId.value === id) {
      activeChatId.value = null
    }
  }

  function updateChatTitle(id, title) {
    const chat = chats.value.find((c) => c.id === id)
    if (chat && !chat.title) chat.title = title
  }

  function streamMessage(chatId, content, signal) {
    return api.postStream(`/ai/chats/${chatId}/message/`, { message: content }, signal)
  }

  function streamRetry(chatId, messageId, signal) {
    return api.postStream(`/ai/chats/${chatId}/messages/${messageId}/retry/`, null, signal)
  }

  function streamEdit(chatId, messageId, content, signal) {
    return api.postStream(`/ai/chats/${chatId}/messages/${messageId}/edit/`, { content }, signal)
  }

  async function activateBranch(chatId, messageId) {
    await api.post(`/ai/chats/${chatId}/messages/${messageId}/activate/`)
  }

  return {
    chats,
    activeChatId,
    chatsLoading,
    chatsLoaded,
    chatsHasMore,
    _deletingId,
    fetchChats,
    fetchMoreChats,
    createChat,
    loadChat,
    removeChat,
    updateChatTitle,
    streamMessage,
    streamRetry,
    streamEdit,
    activateBranch,
  }
})
