import React, { useState } from 'react';
import {
  Card,
  Form,
  Input,
  Select,
  DatePicker,
  InputNumber,
  Button,
  Space,
  Collapse,
  Tag,
  Row,
  Col,
  Divider,
} from 'antd';
import {
  SearchOutlined,
  FilterOutlined,
  ClearOutlined,
  SaveOutlined,
  ReloadOutlined,
} from '@ant-design/icons';
import { useFilterFields } from '@/hooks/useFilters';
import { useFilterStore } from '@/stores/filterStore';
import type { TransactionFilters } from '@/types/api';
import dayjs from 'dayjs';

const { Option } = Select;
const { RangePicker } = DatePicker;

interface FilterPanelProps {
  onFiltersChange?: (filters: TransactionFilters) => void;
  showPeriodPresets?: boolean;
  showSavedFilters?: boolean;
}

const FilterPanel: React.FC<FilterPanelProps> = ({
  onFiltersChange,
  showPeriodPresets = true,
  showSavedFilters = true,
}) => {
  const [form] = Form.useForm();
  const [filterName, setFilterName] = useState('');
  const { filters, setFilters, resetFilters, saveFilter, loadFilter, savedFilters, deleteFilter } =
    useFilterStore();
  const { data: filterFields, isLoading: fieldsLoading } = useFilterFields();

  const handleFilterChange = (changedValues: any, allValues: any) => {
    // Convert form values to API format
    const apiFilters: TransactionFilters = {
      tax_year: allValues.tax_year,
      tax_quarter: allValues.tax_quarter,
      categories: allValues.categories,
      amount_range: allValues.amount_range && allValues.amount_range[0] !== undefined && allValues.amount_range[1] !== undefined
        ? [allValues.amount_range[0], allValues.amount_range[1]]
        : undefined,
      tax_status: allValues.tax_status,
      counterparties: allValues.counterparties,
      review_status: allValues.review_status,
      tax_deductible: allValues.tax_deductible,
      risk_level: allValues.risk_level,
      date_range: allValues.date_range && allValues.date_range[0] && allValues.date_range[1]
        ? [allValues.date_range[0].format('YYYY-MM-DD'), allValues.date_range[1].format('YYYY-MM-DD')]
        : undefined,
      tax_period: allValues.tax_period,
    };

    setFilters(apiFilters);
    onFiltersChange?.(apiFilters);
  };

  const handleReset = () => {
    form.resetFields();
    resetFilters();
    onFiltersChange?.({});
  };

  const handleSaveFilter = () => {
    if (filterName.trim()) {
      saveFilter(filterName.trim(), filters);
      setFilterName('');
    }
  };

  const handleLoadFilter = (filterId: string) => {
    loadFilter(filterId);
    const savedFilter = savedFilters.find(f => f.id === filterId);
    if (savedFilter) {
      // Convert API format back to form format
      const formValues = {
        ...savedFilter.filters,
        date_range: savedFilter.filters.date_range
          ? [dayjs(savedFilter.filters.date_range[0]), dayjs(savedFilter.filters.date_range[1])]
          : undefined,
      };
      form.setFieldsValue(formValues);
      onFiltersChange?.(savedFilter.filters);
    }
  };

  // Period presets
  const handlePeriodPreset = (preset: string) => {
    const currentYear = new Date().getFullYear();
    const currentQuarter = Math.ceil((new Date().getMonth() + 1) / 3);

    let periodFilter: Partial<TransactionFilters> = {};

    switch (preset) {
      case 'current-quarter':
        periodFilter = { tax_period: `${currentYear}-Q${currentQuarter}` };
        break;
      case 'last-quarter':
        const lastQuarter = currentQuarter === 1 ? 4 : currentQuarter - 1;
        const lastQuarterYear = currentQuarter === 1 ? currentYear - 1 : currentYear;
        periodFilter = { tax_period: `${lastQuarterYear}-Q${lastQuarter}` };
        break;
      case 'current-year':
        periodFilter = { tax_year: [currentYear] };
        break;
      case 'last-year':
        periodFilter = { tax_year: [currentYear - 1] };
        break;
      case 'ytd':
        periodFilter = {
          date_range: [`${currentYear}-01-01`, new Date().toISOString().split('T')[0]],
        };
        break;
    }

    setFilters(periodFilter);
    onFiltersChange?.(periodFilter);

    // Update form with preset values
    if (periodFilter.tax_period) {
      form.setFieldValue('tax_period', periodFilter.tax_period);
    }
    if (periodFilter.tax_year) {
      form.setFieldValue('tax_year', periodFilter.tax_year);
    }
    if (periodFilter.date_range) {
      form.setFieldValue('date_range', [
        dayjs(periodFilter.date_range[0]),
        dayjs(periodFilter.date_range[1]),
      ]);
    }
  };

  return (
    <Card className="filter-panel" title="Filters" extra={
      <Space>
        <Button icon={<ReloadOutlined />} size="small" onClick={handleReset}>
          Reset
        </Button>
      </Space>
    }>
      <Form
        form={form}
        layout="vertical"
        onValuesChange={handleFilterChange}
        size="small"
      >
        {/* Period Presets */}
        {showPeriodPresets && (
          <div style={{ marginBottom: 16 }}>
            <div style={{ marginBottom: 8 }}>Quick Periods:</div>
            <Space wrap>
              <Button size="small" onClick={() => handlePeriodPreset('current-quarter')}>
                Current Quarter
              </Button>
              <Button size="small" onClick={() => handlePeriodPreset('last-quarter')}>
                Last Quarter
              </Button>
              <Button size="small" onClick={() => handlePeriodPreset('current-year')}>
                Current Year
              </Button>
              <Button size="small" onClick={() => handlePeriodPreset('last-year')}>
                Last Year
              </Button>
              <Button size="small" onClick={() => handlePeriodPreset('ytd')}>
                Year to Date
              </Button>
            </Space>
          </div>
        )}

        <Collapse
          size="small"
          ghost
          items={[
            {
              key: '1',
              label: 'Advanced Filters',
              children: (
                <Row gutter={[12, 0]}>
                  {/* Tax Period */}
                  <Col span={12}>
                    <Form.Item name="tax_period" label="Tax Period">
                      <Select placeholder="Select period" allowClear>
                        {filterFields?.tax_quarters?.map((quarter) => (
                          <Option key={quarter} value={quarter}>
                            {quarter}
                          </Option>
                        ))}
                      </Select>
                    </Form.Item>
                  </Col>

                  {/* Tax Year */}
                  <Col span={12}>
                    <Form.Item name="tax_year" label="Tax Year">
                      <Select mode="multiple" placeholder="Select years" allowClear>
                        {filterFields?.tax_years?.map((year) => (
                          <Option key={year} value={year}>
                            {year}
                          </Option>
                        ))}
                      </Select>
                    </Form.Item>
                  </Col>

                  {/* Categories */}
                  <Col span={12}>
                    <Form.Item name="categories" label="Categories">
                      <Select
                        mode="multiple"
                        placeholder="Select categories"
                        allowClear
                        loading={fieldsLoading}
                      >
                        {filterFields?.categories?.map((category) => (
                          <Option key={category} value={category}>
                            {category}
                          </Option>
                        ))}
                      </Select>
                    </Form.Item>
                  </Col>

                  {/* Review Status */}
                  <Col span={12}>
                    <Form.Item name="review_status" label="Review Status">
                      <Select mode="multiple" placeholder="Select statuses" allowClear>
                        {filterFields?.review_statuses?.map((status) => (
                          <Option key={status} value={status}>
                            {status.charAt(0).toUpperCase() + status.slice(1)}
                          </Option>
                        ))}
                      </Select>
                    </Form.Item>
                  </Col>

                  {/* Tax Status */}
                  <Col span={12}>
                    <Form.Item name="tax_status" label="Tax Source">
                      <Select mode="multiple" placeholder="Select tax source" allowClear>
                        {filterFields?.tax_statuses?.map((status) => (
                          <Option key={status} value={status}>
                            {status === 'calculated' ? 'Calculated' : 'Manual Override'}
                          </Option>
                        ))}
                      </Select>
                    </Form.Item>
                  </Col>

                  {/* Risk Level */}
                  <Col span={12}>
                    <Form.Item name="risk_level" label="Risk Level">
                      <Select mode="multiple" placeholder="Select risk levels" allowClear>
                        {filterFields?.risk_levels?.map((level) => (
                          <Option key={level} value={level}>
                            {level}
                          </Option>
                        ))}
                      </Select>
                    </Form.Item>
                  </Col>

                  {/* Date Range */}
                  <Col span={24}>
                    <Form.Item name="date_range" label="Date Range">
                      <RangePicker style={{ width: '100%' }} />
                    </Form.Item>
                  </Col>

                  {/* Amount Range */}
                  <Col span={12}>
                    <Form.Item label="Min Amount">
                      <Form.Item name={['amount_range', 0]} noStyle>
                        <InputNumber
                          style={{ width: '100%' }}
                          placeholder="Min amount"
                          prefix="€"
                        />
                      </Form.Item>
                    </Form.Item>
                  </Col>
                  <Col span={12}>
                    <Form.Item label="Max Amount">
                      <Form.Item name={['amount_range', 1]} noStyle>
                        <InputNumber
                          style={{ width: '100%' }}
                          placeholder="Max amount"
                          prefix="€"
                        />
                      </Form.Item>
                    </Form.Item>
                  </Col>
                </Row>
              ),
            },
          ]}
        />

        {/* Saved Filters */}
        {showSavedFilters && savedFilters.length > 0 && (
          <>
            <Divider style={{ margin: '16px 0 8px' }} />
            <div style={{ marginBottom: 8 }}>Saved Filters:</div>
            <Space wrap>
              {savedFilters.map((filter) => (
                <Tag
                  key={filter.id}
                  closable
                  onClose={(e) => {
                    e.preventDefault();
                    deleteFilter(filter.id);
                  }}
                  style={{ cursor: 'pointer' }}
                  onClick={() => handleLoadFilter(filter.id)}
                >
                  {filter.name}
                </Tag>
              ))}
            </Space>
          </>
        )}

        {/* Save Current Filter */}
        <Divider style={{ margin: '16px 0 8px' }} />
        <Space.Compact style={{ width: '100%' }}>
          <Input
            placeholder="Filter name"
            value={filterName}
            onChange={(e) => setFilterName(e.target.value)}
          />
          <Button
            icon={<SaveOutlined />}
            onClick={handleSaveFilter}
            disabled={!filterName.trim()}
          >
            Save
          </Button>
        </Space.Compact>
      </Form>
    </Card>
  );
};

export default FilterPanel;