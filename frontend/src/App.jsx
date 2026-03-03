import { useState } from 'react'
import { Layout, Typography, Space } from 'antd'
import { InboxOutlined } from '@ant-design/icons'
import FilterBar from './components/FilterBar'
import OrderTable from './components/OrderTable'
import DetailDrawer from './components/DetailDrawer'

const { Header, Content } = Layout

export default function App() {
  const [filters, setFilters]             = useState({})
  const [selectedRecord, setSelectedRecord] = useState(null)
  const [drawerOpen, setDrawerOpen]       = useState(false)

  const handleRowClick = (record) => {
    setSelectedRecord(record)
    setDrawerOpen(true)
  }

  return (
    <Layout style={{ minHeight: '100vh', background: '#f0f2f5' }}>
      <Header
        style={{
          background: '#001529',
          padding: '0 24px',
          display: 'flex',
          alignItems: 'center',
          gap: 12,
        }}
      >
        <InboxOutlined style={{ color: '#1890ff', fontSize: 20 }} />
        <Typography.Title level={4} style={{ color: '#fff', margin: 0 }}>
          Dashboard Magazzino Postvendita
        </Typography.Title>
      </Header>

      <Content style={{ padding: 16 }}>
        <FilterBar onFilter={setFilters} />
        <OrderTable filters={filters} onRowClick={handleRowClick} />
      </Content>

      <DetailDrawer
        open={drawerOpen}
        record={selectedRecord}
        onClose={() => setDrawerOpen(false)}
      />
    </Layout>
  )
}
