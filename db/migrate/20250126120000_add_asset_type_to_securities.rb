class AddAssetTypeToSecurities < ActiveRecord::Migration[7.2]
  def change
    add_column :securities, :asset_type, :string, default: 'stock'
    add_index :securities, :asset_type
  end
end