class CreateInsiderTradings < ActiveRecord::Migration[7.2]
  def change
    create_table :insider_tradings, id: :uuid do |t|
      t.references :security, null: false, foreign_key: true, type: :uuid
      t.string :owner_name
      t.string :relationship
      t.date :transaction_date
      t.string :transaction_type
      t.decimal :cost
      t.integer :shares
      t.decimal :value

      t.timestamps
    end
  end
end
