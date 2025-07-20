class CreateFinvizData < ActiveRecord::Migration[7.2]
  def change
    create_table :finviz_data, id: :uuid do |t|
      t.references :security, null: false, foreign_key: true, type: :uuid
      t.decimal :price
      t.decimal :change
      t.string :change_percent
      t.bigint :volume
      t.bigint :market_cap
      t.decimal :pe_ratio
      t.decimal :forward_pe
      t.decimal :peg
      t.decimal :dividend_yield
      t.decimal :beta
      t.decimal :eps
      t.bigint :shares_outstanding
      t.datetime :updated_at

      t.timestamps
    end
  end
end
