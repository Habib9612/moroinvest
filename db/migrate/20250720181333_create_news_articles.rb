class CreateNewsArticles < ActiveRecord::Migration[7.2]
  def change
    create_table :news_articles, id: :uuid do |t|
      t.references :security, null: false, foreign_key: true, type: :uuid
      t.string :title
      t.text :url
      t.date :publication_date
      t.string :source
      t.text :content

      t.timestamps
    end
  end
end
