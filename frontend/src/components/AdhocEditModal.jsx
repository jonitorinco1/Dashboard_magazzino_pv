import { useEffect } from 'react'
import { Modal, Form, Input, Select, DatePicker, Switch, Button, message } from 'antd'
import dayjs from 'dayjs'
import { patchAdhoc } from '../api/client'

const TIPO_IMBALLO_OPTIONS = [
  'Bancale+scatola',
  'Solo scatola',
  'Cassa',
  'Montato c-cliente',
]

export default function AdhocEditModal({ open, record, onClose, onSaved }) {
  const [form] = Form.useForm()

  useEffect(() => {
    if (open && record) {
      form.setFieldsValue({
        changed_by: '',
        note: record.note,
        programmazione_assemblaggio: record.programmazione_assemblaggio ?? false,
        urgente: record.urgente ?? false,
        manutenzione: record.manutenzione ?? false,
        tipologia_flag: record.tipologia_flag ?? false,
        semaforo: record.semaforo,
        tipo_imballo: record.tipo_imballo,
        tipologia_spedizione: record.tipologia_spedizione,
        commessa_id: record.commessa_id,
        status_pronto_attesa_imballo: record.status_pronto_attesa_imballo ?? false,
        imballi_in_attesa_spedizione: record.imballi_in_attesa_spedizione ?? false,
        spedito_parziale: record.spedito_parziale ?? false,
        date_fine_impegno_sl: record.date_fine_impegno_sl ? dayjs(record.date_fine_impegno_sl) : null,
        date_fine_impegno_commerciali: record.date_fine_impegno_commerciali ? dayjs(record.date_fine_impegno_commerciali) : null,
        anteprima_fattura_data: record.anteprima_fattura_data ? dayjs(record.anteprima_fattura_data) : null,
      })
    }
  }, [open, record])

  const handleOk = async () => {
    try {
      const values = await form.validateFields()
      const payload = {
        changed_by: values.changed_by,
        note: values.note ?? null,
        programmazione_assemblaggio: values.programmazione_assemblaggio,
        urgente: values.urgente,
        manutenzione: values.manutenzione,
        tipologia_flag: values.tipologia_flag,
        semaforo: values.semaforo ?? null,
        tipo_imballo: values.tipo_imballo ?? null,
        tipologia_spedizione: values.tipologia_spedizione ?? null,
        commessa_id: values.commessa_id ?? null,
        status_pronto_attesa_imballo: values.status_pronto_attesa_imballo,
        imballi_in_attesa_spedizione: values.imballi_in_attesa_spedizione,
        spedito_parziale: values.spedito_parziale,
        date_fine_impegno_sl: values.date_fine_impegno_sl?.format('YYYY-MM-DD') ?? null,
        date_fine_impegno_commerciali: values.date_fine_impegno_commerciali?.format('YYYY-MM-DD') ?? null,
        anteprima_fattura_data: values.anteprima_fattura_data?.format('YYYY-MM-DD') ?? null,
      }
      await patchAdhoc(record.order_id, record.order_line_id, payload)
      message.success('Modifiche salvate')
      onSaved()
      onClose()
    } catch (err) {
      if (err?.response?.data?.detail) {
        message.error(err.response.data.detail)
      }
    }
  }

  if (!record) return null

  return (
    <Modal
      title={`Modifica campi — Ordine ${record.order_id} / Riga ${record.order_line_id}`}
      open={open}
      onOk={handleOk}
      onCancel={onClose}
      width={640}
      okText="Salva"
      cancelText="Annulla"
    >
      <Form form={form} layout="vertical" size="small">
        <Form.Item
          name="changed_by"
          label="Modificato da"
          rules={[{ required: true, message: 'Inserisci il tuo nome' }]}
        >
          <Input placeholder="Nome operatore" />
        </Form.Item>

        <Form.Item name="semaforo" label="Semaforo">
          <Select allowClear>
            <Select.Option value="V">🟢 Verde</Select.Option>
            <Select.Option value="G">🟡 Giallo</Select.Option>
            <Select.Option value="R">🔴 Rosso</Select.Option>
          </Select>
        </Form.Item>

        <Form.Item name="note" label="Note">
          <Input.TextArea rows={3} />
        </Form.Item>

        <Form.Item name="commessa_id" label="Commessa">
          <Input />
        </Form.Item>

        <Form.Item name="tipologia_spedizione" label="Tipologia spedizione (Incoterm)">
          <Input />
        </Form.Item>

        <Form.Item name="tipo_imballo" label="Tipo imballo">
          <Select allowClear>
            {TIPO_IMBALLO_OPTIONS.map((o) => (
              <Select.Option key={o} value={o}>{o}</Select.Option>
            ))}
          </Select>
        </Form.Item>

        <Form.Item name="date_fine_impegno_sl" label="Data fine impegno SL">
          <DatePicker format="DD/MM/YYYY" style={{ width: '100%' }} />
        </Form.Item>

        <Form.Item name="date_fine_impegno_commerciali" label="Data fine impegno Commerciali">
          <DatePicker format="DD/MM/YYYY" style={{ width: '100%' }} />
        </Form.Item>

        <Form.Item name="anteprima_fattura_data" label="Anteprima fattura (data)">
          <DatePicker format="DD/MM/YYYY" style={{ width: '100%' }} />
        </Form.Item>

        <Form.Item name="programmazione_assemblaggio" label="Programmazione assemblaggio" valuePropName="checked">
          <Switch />
        </Form.Item>
        <Form.Item name="urgente" label="Urgente" valuePropName="checked">
          <Switch />
        </Form.Item>
        <Form.Item name="manutenzione" label="Manutenzione" valuePropName="checked">
          <Switch />
        </Form.Item>
        <Form.Item name="tipologia_flag" label="Tipologia" valuePropName="checked">
          <Switch />
        </Form.Item>
        <Form.Item name="status_pronto_attesa_imballo" label="Pronto in attesa imballo" valuePropName="checked">
          <Switch />
        </Form.Item>
        <Form.Item name="imballi_in_attesa_spedizione" label="Imballi in attesa spedizione" valuePropName="checked">
          <Switch />
        </Form.Item>
        <Form.Item name="spedito_parziale" label="Spedito parziale" valuePropName="checked">
          <Switch />
        </Form.Item>
      </Form>
    </Modal>
  )
}
