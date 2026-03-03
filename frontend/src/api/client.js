import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
})

export const getOrders = (params) =>
  api.get('/orders/status', { params }).then((r) => r.data)

export const getOrderDetail = (orderId, orderLineId) =>
  api.get(`/orders/status/${orderId}/${orderLineId}`).then((r) => r.data)

export const patchAdhoc = (orderId, orderLineId, data) =>
  api.post(`/orders/status/${orderId}/${orderLineId}/adhoc`, data).then((r) => r.data)
