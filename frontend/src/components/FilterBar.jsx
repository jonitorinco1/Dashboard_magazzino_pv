import { useState } from 'react'
import { Form, Input, Select, DatePicker, Button, Row, Col, Card } from 'antd'
import { SearchOutlined, ClearOutlined } from '@ant-design/icons'
import dayjs from 'dayjs'

const { RangePicker } = DatePicker

export default function FilterBar({ onFilter }) {
  const [form] = Form.useForm()
  const [expanded, setExpanded] = useState(false)

  const handleSearch = () => {
    const values = form.getFieldsValue()
    const params = {}

    if (values.order_id)        params.order_id = values.order_id
    if (values.customer_id)     params.customer_id = values.customer_id
    if (values.ragione_sociale) params.ragione_sociale = values.ragione_sociale
    if (values.commessa_id)     params.commessa_id = values.commessa_id
    if (values.semaforo)        params.semaforo = values.semaforo

    if (values.programmazione_assemblaggio !== undefined && values.programmazione_assemblaggio !== null)
      params.programmazione_assemblaggio = values.programmazione_assemblaggio
    if (values.urgente !== undefined && values.urgente !== null)
      params.urgente = values.urgente
    if (values.manutenzione !== undefined && values.manutenzione !== null)
      params.manutenzione = values.manutenzione
    if (values.status_pronto_attesa_imballo !== undefined && values.status_pronto_attesa_imballo !== null)
      params.status_pronto_attesa_imballo = values.status_pronto_attesa_imballo
    if (values.imballi_in_attesa_spedizione !== undefined && values.imballi_in_attesa_spedizione !== null)
      params.imballi_in_attesa_spedizione = values.imballi_in_attesa_spedizione
    if (values.spedito_parziale !== undefined && values.spedito_parziale !== null)
      params.spedito_parziale = values.spedito_parziale

    if (values.range_passaggio_magazzino?.[0])
      params.date_passaggio_magazzino_from = values.range_passaggio_magazzino[0].format('YYYY-MM-DD')
    if (values.range_passaggio_magazzino?.[1])
      params.date_passaggio_magazzino_to = values.range_passaggio_magazzino[1].format('YYYY-MM-DD')
    if (values.range_spedizione?.[0])
      params.date_spedizione_from = values.range_spedizione[0].format('YYYY-MM-DD')
    if (values.range_spedizione?.[1])
      params.date_spedizione_to = values.range_spedizione[1].format('YYYY-MM-DD')

    onFilter(params)
  }

  const handleReset = () => {
    form.resetFields()
    onFilter({})
  }

  const boolOptions = [
    { value: true,  label: 'Sì' },
    { value: false, label: 'No' },
  ]

  return (
    <Card
      size="small"
      style={{ marginBottom: 16 }}
      title="Filtri"
      extra={
        <Button type="link" onClick={() => setExpanded(!expanded)}>
          {expanded ? 'Meno filtri ▲' : 'Più filtri ▼'}
        </Button>
      }
    >
      <Form form={form} layout="vertical" onFinish={handleSearch}>
        <Row gutter={12}>
          <Col xs={24} sm={12} md={6} lg={4}>
            <Form.Item name="order_id" label="Ordine">
              <Input placeholder="Cerca ordine..." allowClear />
            </Form.Item>
          </Col>
          <Col xs={24} sm={12} md={6} lg={4}>
            <Form.Item name="customer_id" label="Cod. cliente">
              <Input placeholder="Cerca cliente..." allowClear />
            </Form.Item>
          </Col>
          <Col xs={24} sm={12} md={6} lg={5}>
            <Form.Item name="ragione_sociale" label="Ragione sociale">
              <Input placeholder="Cerca ragione sociale..." allowClear />
            </Form.Item>
          </Col>
          <Col xs={24} sm={12} md={6} lg={3}>
            <Form.Item name="semaforo" label="Semaforo">
              <Select allowClear placeholder="Tutti">
                <Select.Option value="V">🟢 Verde</Select.Option>
                <Select.Option value="G">🟡 Giallo</Select.Option>
                <Select.Option value="R">🔴 Rosso</Select.Option>
              </Select>
            </Form.Item>
          </Col>
          <Col xs={24} sm={12} md={8} lg={6}>
            <Form.Item name="range_passaggio_magazzino" label="Passaggio magazzino">
              <RangePicker format="DD/MM/YYYY" style={{ width: '100%' }} />
            </Form.Item>
          </Col>
        </Row>

        {expanded && (
          <Row gutter={12}>
            <Col xs={24} sm={12} md={6} lg={4}>
              <Form.Item name="commessa_id" label="Commessa">
                <Input placeholder="Cerca commessa..." allowClear />
              </Form.Item>
            </Col>
            <Col xs={24} sm={12} md={8} lg={6}>
              <Form.Item name="range_spedizione" label="Data spedizione">
                <RangePicker format="DD/MM/YYYY" style={{ width: '100%' }} />
              </Form.Item>
            </Col>
            <Col xs={12} sm={6} md={4} lg={3}>
              <Form.Item name="urgente" label="Urgente">
                <Select allowClear placeholder="Tutti" options={boolOptions} />
              </Form.Item>
            </Col>
            <Col xs={12} sm={6} md={4} lg={3}>
              <Form.Item name="manutenzione" label="Manutenzione">
                <Select allowClear placeholder="Tutti" options={boolOptions} />
              </Form.Item>
            </Col>
            <Col xs={12} sm={6} md={4} lg={4}>
              <Form.Item name="programmazione_assemblaggio" label="Prog. assemblaggio">
                <Select allowClear placeholder="Tutti" options={boolOptions} />
              </Form.Item>
            </Col>
            <Col xs={12} sm={6} md={4} lg={3}>
              <Form.Item name="spedito_parziale" label="Sped. parziale">
                <Select allowClear placeholder="Tutti" options={boolOptions} />
              </Form.Item>
            </Col>
            <Col xs={12} sm={6} md={4} lg={4}>
              <Form.Item name="status_pronto_attesa_imballo" label="Pronto att. imballo">
                <Select allowClear placeholder="Tutti" options={boolOptions} />
              </Form.Item>
            </Col>
            <Col xs={12} sm={6} md={4} lg={4}>
              <Form.Item name="imballi_in_attesa_spedizione" label="Imballi att. sped.">
                <Select allowClear placeholder="Tutti" options={boolOptions} />
              </Form.Item>
            </Col>
          </Row>
        )}

        <Row gutter={8}>
          <Col>
            <Button type="primary" htmlType="submit" icon={<SearchOutlined />}>
              Cerca
            </Button>
          </Col>
          <Col>
            <Button icon={<ClearOutlined />} onClick={handleReset}>
              Reset
            </Button>
          </Col>
        </Row>
      </Form>
    </Card>
  )
}
