class CreateAnalystTargets < ActiveRecord::Migration[7.2]
  def change
    create_table :analyst_targets, id: :uuid do |t|
      t.references :security, null: false, foreign_key: true, type: :uuid
      t.decimal :target_price
      t.string :recommendation
      t.string :rating
      t.datetime :rating_date

      t.timestamps
    end
  end
end
